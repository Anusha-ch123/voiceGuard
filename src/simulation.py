"""One bounded synthetic producer per local server. Stop drains submitted calls."""
import random
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from .engine import Invalid
from .scenarios import SCENARIOS
from .store import Conflict


class Simulation:
    def __init__(self,store):
        self.store=store
        self.lock=threading.Lock()
        self.stop_event=threading.Event()
        self.thread=None
        self.data={"state":"idle"}

    def status(self):
        with self.lock:
            return self.data.copy()

    def stop(self):
        self.stop_event.set()
        return self.status()

    def start(self,settings):
        limits={"count":(1,10000,100),"rate":(1,200,10),"workers":(1,8,2),
                "seed":(0,9999999,17),"pairs":(0,30,2),"risk_percent":(0,100,35),
                "burst":(1,32,1),"seconds":(1,3600,60)}
        config={}
        if not isinstance(settings,dict) or settings.keys()-limits.keys():
            raise Invalid("invalid simulator settings")
        for key,(lo,hi,default) in limits.items():
            val=settings.get(key,default)
            if type(val) is not int or not lo<=val<=hi:
                raise Invalid("simulator setting out of bounds")
            config[key]=val
        with self.lock:
            if self.thread and self.thread.is_alive():
                raise Conflict("simulation in progress")
            self.stop_event.clear()
            self.data=dict(state="running",received=0,processed=0,failed=0,violations=0,reviews=0,
                           in_flight=0,rate=0,run=uuid.uuid4().hex[:12])
            self.thread=threading.Thread(target=self._run,args=(config,self.data["run"]),daemon=True)
            self.thread.start()
            return self.data.copy()

    def _run(self,c,run):
        rng=random.Random(c["seed"])
        pending=set()
        start=time.monotonic()
        def collect(done):
            for f in done:
                with self.lock:
                    try:
                        r=f.result()
                        self.data["processed"]+=1
                        self.data["violations"]+=r["outcome"]=="violation"
                        self.data["reviews"]+=r["review"]
                    except Exception:
                        self.data["failed"]+=1
                    self.data["in_flight"]-=1
                    self.data["rate"]=self.data["processed"]/max(.001,time.monotonic()-start)
        try:
            with ThreadPoolExecutor(c["workers"]) as pool:
                for i in range(c["count"]):
                    delay=start+(i//c["burst"])*c["burst"]/c["rate"]-time.monotonic()
                    if self.stop_event.wait(min(max(0,delay),max(0,start+c["seconds"]-time.monotonic()))) or time.monotonic()-start>=c["seconds"]:
                        break
                    if len(pending)>=c["workers"]*2:
                        done,pending=wait(pending,return_when=FIRST_COMPLETED)
                        collect(done)
                    scenario=rng.choice(["OTP request","Loan guarantee","Multiple violations"]) if rng.randrange(100)<c["risk_percent"] else "Service enquiry"
                    turns=SCENARIOS["Service enquiry"]*rng.randint(0,c["pairs"])+SCENARIOS[scenario]
                    call=dict(call_id=f"sim-{run}-{i}",agent_id=f"demo-{rng.randrange(4)+1}",turns=[dict(role=r,text=t) for r,t in turns])
                    pending.add(pool.submit(self.store.submit,call))
                    with self.lock:
                        self.data["received"]+=1
                        self.data["in_flight"]+=1
                    done={f for f in pending if f.done()}
                    pending-=done
                    collect(done)
                collect(pending)
            state="stopped" if self.stop_event.is_set() else "completed"
        except Exception:
            state="failed"
        with self.lock:
            self.data["state"]=state
