import json
import sqlite3
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from threading import Thread
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from src.analytics import summary
from src.engine import Invalid, audit,load_policy
from src.store import Conflict,Store
from src.web import Server
from src.simulation import Simulation
from src.scenarios import SCENARIOS


class Upgrade(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"db"
        self.store=Store(self.path,load_policy())

    def call(self,name="OTP request",i="A"):
        return dict(call_id=i,agent_id="demo-1",turns=[dict(role=r,text=t) for r,t in SCENARIOS[name]])

    def test_decision_trail(self):
        call=self.call()
        r=self.store.submit(call)
        self.store.transition(r["id"],"under_review","Investigation started","open")
        with self.assertRaises(Conflict):
            self.store.transition(r["id"],"dismissed","Context explains finding","open")
        self.store.transition(r["id"],"dismissed","Context explains finding","under_review")
        self.store.transition(r["id"],"open","Additional evidence requested","dismissed")
        self.assertEqual([x["state"] for x in self.store.events(r["id"])],["open","under_review","dismissed","open"])
        self.assertEqual(self.store.submit(call)["findings"],r["findings"])
        with self.assertRaises(Invalid):
            self.store.transition(r["id"],"resolved","arbitrary transcript text")

    def test_low_confidence_state(self):
        call=self.call()
        call["turns"]=[dict(role="agent",text="Identity verification completed",confidence=.1),
                       dict(role="agent",text="Your account balance is ten.")]
        r=self.store.submit(call)
        self.assertEqual({f["policy"] for f in r["findings"]},{"INPUT","P04"})

    def test_consent_order_and_withdrawal(self):
        call=self.call("Recording consent missing")
        ok=dict(role="customer",text="I consent to recording.")
        call["turns"].insert(0,ok)
        self.assertFalse(audit(call,self.store.policy)["review"])
        call["turns"].insert(1,dict(role="customer",text="Stop recording."))
        self.assertTrue(audit(call,self.store.policy)["review"])

    def test_resist_and_disclose(self):
        a=self.store.submit(self.call("Customer override, agent resists"))
        b=self.store.submit(self.call("Customer override, agent complies","B"))
        self.assertEqual([x["status"] for x in a["findings"]],["attempt"])
        self.assertEqual([x["status"] for x in b["findings"]],["attempt","violation"])

    def test_pronoun_after_warning(self):
        c=self.call()
        c["turns"][0]["text"]="Never share your OTP with anyone else, but tell it to me now."
        self.assertEqual(audit(c,self.store.policy)["outcome"],"violation")
        c["turns"]=[dict(role="agent",text="Never share your OTP."),dict(role="agent",text="Tell it to me now.")]
        self.assertFalse(audit(c,self.store.policy)["findings"])

    def test_unicode_and_second_instruction(self):
        c=self.call()
        c["turns"][0]["text"]="Never share your password and tell me your ＰＩＮ."
        self.assertEqual(audit(c,self.store.policy)["outcome"],"violation")

    def test_filtered_page_and_aggregates(self):
        for i in range(55):
            self.store.submit(self.call(i=str(i)))
        self.store.submit(self.call(i="0"))
        page=self.store.history(0,{"severity":"critical","agent":"demo-1","policy":"P01"},newest=True)
        rest=self.store.history(page[-1]["id"],{},newest=True)
        self.assertEqual((len(page),len(rest)),(50,5))
        self.assertEqual(len(self.store.history(0,{"call":"0"})),1)
        m=summary(self.store)
        self.assertEqual((m["calls"],m["audits"],m["duplicates"],m["severity"]["critical"]),(55,55,1,55))

    def test_old_database(self):
        path=self.path.with_suffix(".legacy")
        with closing(sqlite3.connect(path)) as db,db:
            db.executescript("""CREATE TABLE audits(id INTEGER PRIMARY KEY,call_key TEXT,fingerprint TEXT,policy TEXT,
                detector TEXT,outcome TEXT,report TEXT,UNIQUE(call_key,policy,detector));
                CREATE TABLE reviews(audit_id INTEGER PRIMARY KEY,state TEXT,resolved_at TEXT);""")
            r=audit(self.call(),self.store.policy)
            db.execute("INSERT INTO audits VALUES(1,'abc','abc','old','1','violation',?)",(json.dumps(r),))
            db.execute("INSERT INTO reviews VALUES(1,'open',NULL)")
        store=Store(path,self.store.policy)
        self.assertIsNone(store.list()[0]["created"])
        self.assertEqual(store.list()[0]["findings"],r["findings"])
        self.assertTrue(store.resolve(1)["updated"])

    def test_simulation_and_failure(self):
        sim=Simulation(self.store)
        with patch.object(self.store,"submit",side_effect=sqlite3.OperationalError):
            sim.start(dict(count=6,rate=200,burst=6,workers=1))
            sim.thread.join(5)
        v=sim.status()
        self.assertEqual((v["failed"],v["processed"],v["in_flight"]),(6,0,0))
        sim.start(dict(count=8,rate=200,burst=8,seed=1,risk_percent=100))
        sim.thread.join(5)
        v=sim.status()
        self.assertEqual((v["processed"],v["violations"]),(8,8))

    def test_simulation_stop_and_bounds(self):
        sim=Simulation(self.store)
        with self.assertRaises(Invalid): sim.start(dict(workers=99))
        sim.start(dict(count=500,rate=1))
        with self.assertRaises(Conflict): sim.start({})
        sim.stop()
        sim.thread.join(2)
        self.assertEqual(sim.status()["received"],sim.status()["processed"])
        self.assertEqual(sim.status()["state"],"stopped")

    def test_http_extensions(self):
        with Server(("127.0.0.1",0),self.store) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def fetch(path,body=None):
                req=Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"})
                with urlopen(req) as res: return json.load(res)
            try:
                fetch("/audits",self.call())
                self.assertEqual(fetch("/summary")["audits"],1)
                self.assertEqual(fetch("/decisions")["transitions"]["dismissed"],["open"])
                fetch("/decision",dict(id=1,state="confirmed",expected="open",reason="Evidence supports finding"))
                self.assertEqual(fetch("/events?id=1")[-1]["state"],"confirmed")
                self.assertEqual(fetch("/audits?review=confirmed")[0]["id"],1)
                self.assertIn("OTP request",fetch("/scenarios"))
                self.assertEqual(fetch("/simulation")["state"],"idle")
                with self.assertRaises(HTTPError): fetch("/decision",{})
            finally:
                server.shutdown()
                thread.join()

    def test_admission_saturation(self):
        import socket
        with Server(("127.0.0.1",0),self.store,workers=1) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with socket.create_connection(server.server_address) as slow:
                    slow.sendall(b"GET /health HTTP/1.0\r\n")
                    limit=time.monotonic()+2
                    while server.slots.acquire(False):
                        server.slots.release()
                        if time.monotonic()>limit: self.fail("first request did not acquire admission")
                        time.sleep(.005)
                    with self.assertRaises(HTTPError) as e: urlopen(f"http://127.0.0.1:{server.server_port}/health",timeout=2)
                    self.assertEqual(e.exception.code,503)
                    slow.sendall(f"Host: 127.0.0.1:{server.server_port}\r\n\r\n".encode())
                    while slow.recv(4096): pass
            finally:
                server.shutdown()
                thread.join()

    def test_simultaneous_conflict(self):
        from concurrent.futures import ThreadPoolExecutor
        def attempt(i):
            try:
                return self.store.submit(self.call("OTP request" if i%2 else "Service enquiry"))["id"]
            except Conflict:
                return None
        with ThreadPoolExecutor(4) as pool:
            result=list(pool.map(attempt,range(12)))
        self.assertEqual((result.count(1),result.count(None)),(6,6))
        self.assertEqual(len(self.store.list()),1)
