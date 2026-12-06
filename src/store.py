import hashlib
import json
import sqlite3
import time
from .cases import TRANSITIONS, REASONS
from contextlib import closing
from .engine import audit, canonical, Invalid


class Conflict(Invalid):
    pass


class Store:
    def __init__(self, path, policy):
        self.path, self.policy = path, policy
        with closing(self.connect()) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS audits(id INTEGER PRIMARY KEY, call_key TEXT, fingerprint TEXT,
                policy TEXT, detector TEXT, outcome TEXT, report TEXT,
                UNIQUE(call_key, policy, detector));
            CREATE TABLE IF NOT EXISTS reviews(audit_id INTEGER PRIMARY KEY REFERENCES audits(id),
                state TEXT NOT NULL DEFAULT 'open', resolved_at TEXT);
            CREATE INDEX IF NOT EXISTS by_outcome ON audits(outcome,id);
            """)

            db.execute("BEGIN IMMEDIATE")
            try:
                fields={row[1] for row in db.execute("PRAGMA table_info(audits)")}
                for name, kind in (("created","TEXT"),("agent","TEXT"),("duration_ms","REAL"),("replays","INTEGER DEFAULT 0")):
                    if name not in fields:
                        db.execute(f"ALTER TABLE audits ADD COLUMN {name} {kind}")
                db.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,audit_id INTEGER REFERENCES audits(id),state TEXT,reason TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP)")
                db.execute("CREATE INDEX IF NOT EXISTS audit_time ON audits(created,id)")
                db.execute("CREATE INDEX IF NOT EXISTS audit_agent ON audits(agent,id)")
                db.execute("CREATE INDEX IF NOT EXISTS review_events ON events(audit_id,id)")
                db.commit()
            except Exception:
                db.rollback()
                raise

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def submit(self, call):
        start=time.perf_counter()
        report = audit(call, self.policy)
        key = hashlib.sha256(call["call_id"].encode()).hexdigest()
        digest = hashlib.sha256(canonical(call)).hexdigest()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT id,fingerprint FROM audits WHERE call_key=? AND policy=? AND detector=?",
                             (key,report["policy_hash"],report["detector"])).fetchone()
            if old:
                if old[1] != digest:
                    raise Conflict("call identifier reused with changed content")
                db.execute("UPDATE audits SET replays=replays+1 WHERE id=?",(old[0],))
                return dict(id=old[0],duplicate=True,**report)
            cursor = db.execute("INSERT INTO audits(call_key,fingerprint,policy,detector,outcome,report,created,agent,duration_ms) VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP,?,?)",
                                (key,digest,report["policy_hash"],report["detector"],report["outcome"],json.dumps(report),call.get("agent_id"),(time.perf_counter()-start)*1000))
            if report["review"]:
                db.execute("INSERT INTO events(audit_id,state,reason) VALUES(?,?,?)",(cursor.lastrowid,"open","Automated escalation"))
                db.execute("INSERT INTO reviews(audit_id) VALUES(?)",(cursor.lastrowid,))
            return dict(id=cursor.lastrowid,duplicate=False,**report)

    def list(self, after=0, reviews=False, outcome=None):
        return self.history(after, {"outcome":outcome} if outcome else {}, reviews)

    def history(self, cursor, filters, reviews=False, newest=False):
        conditions=["a.id < ?" if newest and cursor else "a.id > ?"]
        params=[cursor]
        if reviews:
            conditions.append("r.state IN ('open','under_review','confirmed')")
        if filters.get("cases") == "all":
            conditions.append("r.audit_id IS NOT NULL")
        for key,col in {"outcome":"a.outcome","review":"r.state","agent":"a.agent",
                        "severity":"json_extract(a.report,'$.severity')","id":"a.id"}.items():
            if filters.get(key):
                conditions.append(col+"=?")
                params.append(filters[key])
        if filters.get("call"):
            conditions.append("a.call_key=?")
            params.append(hashlib.sha256(filters["call"].encode()).hexdigest())
        if filters.get("policy"):
            conditions.append("EXISTS (SELECT 1 FROM json_each(a.report,'$.findings') f WHERE json_extract(f.value,'$.policy')=?)")
            params.append(filters["policy"])
        for key,op in (("from",">="),("to","<=")):
            if filters.get(key):
                conditions.append("date(a.created)"+op+"?")
                params.append(filters[key])
        sql="""SELECT a.id,a.report,r.state,a.created,a.agent,a.duration_ms,a.call_key,a.replays
               FROM audits a LEFT JOIN reviews r ON r.audit_id=a.id WHERE """
        sql+=" AND ".join(conditions)+" ORDER BY a.id "+("DESC" if newest else "ASC")+" LIMIT 50"
        with closing(self.connect()) as db:
            return [dict(id=i,review_state=state,created=created,agent_id=agent,duration_ms=ms,
                         call_ref=key[:12],duplicates=replays,**json.loads(report))
                    for i,report,state,created,agent,ms,key,replays in db.execute(sql,params)]

    def events(self,i):
        with closing(self.connect()) as db:
            return [dict(state=s,reason=r,created=t) for s,r,t in db.execute(
                "SELECT state,reason,created FROM events WHERE audit_id=? ORDER BY id",(i,))]

    def transition(self,i,state,reason,expected=None):
        if reason not in REASONS or state not in TRANSITIONS:
            raise Invalid("unknown review decision or reason")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            old=db.execute("SELECT state FROM reviews WHERE audit_id=?",(i,)).fetchone()
            if not old or state not in TRANSITIONS[old[0]] or expected and old[0]!=expected:
                raise Conflict("review state changed or transition unavailable")
            db.execute("UPDATE reviews SET state=?,resolved_at=CASE WHEN ? IN ('resolved','dismissed') THEN CURRENT_TIMESTAMP END WHERE audit_id=?",(state,state,i))
            db.execute("INSERT INTO events(audit_id,state,reason) VALUES(?,?,?)",(i,state,reason))
            return {"updated":True,"state":state}

    def resolve(self,i):
        try:
            return self.transition(i,"resolved","Corrective action complete")
        except Conflict:
            return {"updated":False}

    def metrics(self):
        with closing(self.connect()) as db:
            return dict(outcomes=dict(db.execute("SELECT outcome,count(*) FROM audits GROUP BY outcome")),
                        open_reviews=db.execute("SELECT count(*) FROM reviews WHERE state IN ('open','under_review','confirmed')").fetchone()[0])
