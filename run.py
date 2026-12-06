import argparse
import json
import sqlite3
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from src.engine import LIMIT, Invalid, load_policy
from src.store import Store
from src.web import Server

ROOT=Path(__file__).resolve().parent

def example(i, role, text):
    return {"call_id":f"sample-{i}","turns":[{"role":role,"text":text}]}

def evaluate(holdout=False):
    start=time.perf_counter()
    matrix=Counter()
    rows=[]
    with tempfile.TemporaryDirectory() as directory:
        store=Store(Path(directory)/"audit.db",load_policy())
        for i,(role,text,label) in enumerate(json.loads((ROOT/("data/holdout.json" if holdout else "data/cases.json")).read_text())):
            report=store.submit(example(i,role,text))
            matrix[label,report["outcome"]]+=1
            rows.append(dict(expected=label,**report))
        metrics=store.metrics()
    tp=matrix["violation","violation"]
    pred=sum(v for (a,b),v in matrix.items() if b=="violation")
    actual=sum(v for (a,b),v in matrix.items() if a=="violation")
    summary=dict(cases=len(rows),correct=sum(v for (a,b),v in matrix.items() if a==b),precision=tp/pred if pred else None,
                 recall=tp/actual if actual else None,f1=2*tp/(pred+actual) if pred+actual else None,
                 metrics=metrics,elapsed_seconds=time.perf_counter()-start,rows=rows)
    (ROOT/"reports").mkdir(exist_ok=True)
    (ROOT/("reports/holdout.json" if holdout else "reports/evaluation.json")).write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k!="rows"},indent=2))

def ingest(store, stream):
    errors=0
    while line:=stream.readline(LIMIT+1):
        try:
            if len(line)>LIMIT:
                while line and not line.endswith(b"\n"):
                    line=stream.readline(LIMIT+1)
                raise Invalid("oversized line")
            print(json.dumps(store.submit(json.loads(line))))
        except (ValueError,TypeError,RecursionError,sqlite3.Error):
            errors+=1
            print(json.dumps({"error":"invalid, conflicting or unavailable; inspect source row"}))
    return int(bool(errors))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["evaluate","holdout","serve","ingest"])
    p.add_argument("file",nargs="?")
    p.add_argument("--db",default="audits.db")
    p.add_argument("--port",default=8080,type=int)
    p.add_argument("--workers",default=4,type=int,choices=range(1,33))
    args=p.parse_args()
    if args.mode in {"evaluate","holdout"}:
        evaluate(args.mode=="holdout")
    else:
        store=Store(args.db,load_policy())
        if args.mode=="serve":
            with Server(("127.0.0.1",args.port),store,args.workers) as server:
                print(f"Open http://127.0.0.1:{args.port}",flush=True)
                server.serve_forever()
        elif args.file:
            with open(args.file,"rb") as stream:
                sys.exit(ingest(store,stream))
        else:
            sys.exit(ingest(store,sys.stdin.buffer))
