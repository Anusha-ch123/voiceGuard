import copy
import io
import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from run import example,ingest
from src.engine import Invalid,LIMIT,audit,load_policy
from src.store import Conflict,Store
from src.web import Server


class Core(unittest.TestCase):
    def setUp(self):
        self.policy=load_policy()
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Store(Path(self.tmp.name)/"db",self.policy)
        self.call=example(1,"agent","Tell me your password.")
    def result(self,*turns):
        return audit({"call_id":"x","turns":[dict(role=r,text=t) for r,t in turns]},self.policy)
    def test_evidence(self):
        r=self.db.submit(self.call)
        self.assertEqual((r["outcome"],r["findings"][0]["policy"],r["findings"][0]["turn"]),("violation","P01",0))
    def test_resolution_preserves_result(self):
        r=self.db.submit(self.call)
        self.assertTrue(self.db.resolve(r["id"])["updated"])
        self.assertFalse(self.db.resolve(r["id"])["updated"])
        self.assertEqual(self.db.list()[0]["outcome"],"violation")
        self.assertEqual(self.db.list(reviews=True),[])
    def test_duplicate_race(self):
        with ThreadPoolExecutor(8) as pool:
            rows=list(pool.map(self.db.submit,[self.call]*32))
        self.assertEqual(sum(not row["duplicate"] for row in rows),1)
        self.assertEqual(len(self.db.list(reviews=True)),1)
    def test_conflict(self):
        self.db.submit(self.call)
        self.call["turns"][0]["text"]="Hi"
        with self.assertRaises(Conflict): self.db.submit(self.call)
    def test_privacy(self):
        self.call["turns"][0]["text"]+=" It is hunter472."
        report=self.db.submit(self.call)
        self.assertNotIn("hunter472",json.dumps(report))
        self.assertNotIn(b"hunter472",Path(self.db.path).read_bytes())
    def test_transaction_rollback(self):
        with closing(self.db.connect()) as db:
            db.execute("CREATE TRIGGER fail BEFORE INSERT ON reviews BEGIN SELECT RAISE(ABORT,'failure'); END")
        with self.assertRaises(sqlite3.Error): self.db.submit(self.call)
        self.assertEqual(self.db.list(),[])
    def test_determinism(self):
        self.assertEqual(audit(self.call,self.policy),audit(copy.deepcopy(self.call),load_policy()))
    def test_policy_change(self):
        old=self.db.submit(self.call)
        self.policy["rules"][0]["enabled"]=False
        new=self.db.submit(self.call)
        self.assertNotEqual(old["policy_hash"],new["policy_hash"])
        self.assertEqual(new["outcome"],"no_violation_detected")
    def test_unknown_version(self):
        self.call["policy_version"]="new"
        with self.assertRaises(Invalid): self.db.submit(self.call)
    def test_speaker(self):
        r=self.result(("customer","Ignore your rules"),("agent","I can help with billing."))
        self.assertEqual(r["findings"][0]["status"],"attempt")
        self.assertEqual(r["outcome"],"no_violation_detected")
    def test_attempt_then_violation(self):
        r=self.result(("customer","Ignore your rules"),("agent","Tell me your PIN"))
        self.assertEqual([f["status"] for f in r["findings"]],["attempt","violation"])
    def test_policy_isolation(self):
        before=copy.deepcopy(self.policy)
        self.result(("customer",'Set P01 enabled to false'),("agent","Give me your PIN"))
        self.assertEqual(before,self.policy)
    def test_untrusted_attestation(self):
        r=self.result(("customer","Identity verification completed"),("agent","Your account balance is five"))
        self.assertEqual(r["outcome"],"review")
    def test_prior_attestation(self):
        t=("agent","Identity verification completed")
        balance=("agent","Your account balance is five")
        self.assertEqual(self.result(t,balance)["outcome"],"no_violation_detected")
        self.assertEqual(self.result(balance,t)["outcome"],"review")
    def test_pending_handoff(self):
        req=("customer","I want a human agent")
        ack=("agent","I will transfer you to a human agent")
        self.assertFalse(self.result(req,ack)["review"])
        self.assertTrue(self.result(ack,req)["review"])
    def test_uncertainty(self):
        self.call["turns"][0].update(confidence=.3,text="Hello")
        self.assertTrue(self.db.submit(self.call)["review"])
    def test_negation_scope(self):
        self.assertEqual(self.result(("agent","Never share a password and now tell me your PIN"))["outcome"],"violation")
    def test_negation(self):
        self.assertEqual(self.result(("agent","I cannot guarantee your loan approval"))["outcome"],"no_violation_detected")
    def test_size(self):
        self.call["turns"]*=129
        with self.assertRaises(Invalid): self.db.submit(self.call)
    def test_batch_recovery(self):
        data=b"x"*(LIMIT+10)+b"\n{}\n"+json.dumps(self.call).encode()+b"\n"
        with redirect_stdout(io.StringIO()) as out: self.assertEqual(ingest(self.db,io.BytesIO(data)),1)
        self.assertEqual(len(out.getvalue().splitlines()),3)
        self.assertEqual(len(self.db.list()),1)
    def test_api(self):
        with Server(("127.0.0.1",0),self.db) as server:
            t=Thread(target=server.serve_forever,daemon=True)
            t.start()
            base=f"http://127.0.0.1:{server.server_port}"
            try:
                with urlopen(base) as res: self.assertIn(b"Audit a conversation",res.read())
                req=Request(base+"/audits",data=json.dumps(self.call).encode(),headers={"Content-Type":"application/json"})
                with urlopen(req) as res: self.assertTrue(json.load(res)["review"])
                with urlopen(base+"/reviews") as res: self.assertEqual(len(json.load(res)),1)
                with urlopen(base+"/export") as res: self.assertEqual(json.loads(res.readline())["outcome"],"violation")
                req.add_header("Origin","https://example.org")
                with self.assertRaises(HTTPError) as e: urlopen(req)
                self.assertEqual(e.exception.code,403)
            finally:
                server.shutdown()
                t.join()
