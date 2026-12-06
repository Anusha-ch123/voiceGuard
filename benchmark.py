"""Closed-loop local storage benchmark with bounded work in flight."""
import argparse
import json
import os
import platform
import random
try:
    import resource
except ImportError:  # Windows
    resource = None
import sqlite3
import datetime
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from run import ROOT, example
from src.engine import load_policy
from src.store import Store


def workload(i):
    rng=random.Random(104729+i)
    cases=json.loads(CASES)
    role,text,_=cases[rng.randrange(len(cases))]
    c=example(i,role,text)
    c["turns"]=[{"role":"customer","text":"I have a question."},{"role":"agent","text":"How can I help?"}]*rng.randrange(1,6)+c["turns"]
    return c

CASES=(ROOT/"data/cases.json").read_text()

def measure(n, workers):
    with tempfile.TemporaryDirectory() as d:
        store=Store(Path(d)/"bench.db",load_policy())
        def one(i):
            call=workload(i)
            start=time.perf_counter_ns()
            store.submit(call)
            return (time.perf_counter_ns()-start)/1e6
        durations=[]
        start=time.perf_counter()
        if workers==1:
            durations=list(map(one,range(n)))
        else:
            with ThreadPoolExecutor(workers) as pool:
                for first in range(0,n,workers*4):
                    durations.extend(pool.map(one,range(first,min(n,first+workers*4))))
        elapsed=time.perf_counter()-start
        assert sum(store.metrics()["outcomes"].values())==n
        from contextlib import closing
        with closing(store.connect()) as db:
            duplicates=db.execute("SELECT coalesce(sum(replays),0) FROM audits").fetchone()[0]
        durations.sort()
        return dict(n=n,workers=workers,seconds=elapsed,calls_s=n/elapsed,mean_ms=sum(durations)/n,max_ms=durations[-1],duplicates=duplicates,failures=0,
                    **{f"p{p}_ms":durations[(n*p+99)//100-1] for p in (50,95,99)},
                    peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--large",type=int,default=100000)
    a=p.parse_args()
    report=dict(measured_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope="synthetic local verification and SQLite commit",seed_base=104729,cpu=platform.processor() or platform.machine(),host_ram_bytes=os.sysconf("SC_PAGE_SIZE")*os.sysconf("SC_PHYS_PAGES") if hasattr(os,"sysconf") else None,python=platform.python_version(),os=platform.platform(),sqlite=sqlite3.sqlite_version,
                logical_cpus=os.cpu_count(),runs=[])
    for n,w in [(100,1)]+[(1000,1),(1000,4)]*3+[(10000,1),(a.large,1)]:
        report["runs"].append(measure(n,w))
        print(report["runs"][-1],flush=True)

    with tempfile.NamedTemporaryFile(mode="w",dir=ROOT/"reports",delete=False) as artifact:
        json.dump(report,artifact,indent=2)
    os.replace(artifact.name,ROOT/"reports/benchmark.json")
