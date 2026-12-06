"""Loopback workstation UI. Fixed pool and bounded admission; no request-body logging."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from threading import BoundedSemaphore
from .simulation import Simulation
from .analytics import summary
from .scenarios import SCENARIOS
from .cases import TRANSITIONS, REASONS
from urllib.parse import urlsplit, parse_qs
from .engine import Invalid, LIMIT
from .store import Conflict


TRANSITIONS_JSON={key: sorted(values) for key,values in TRANSITIONS.items()}


class Server(HTTPServer):
    def __init__(self, address, store, workers=4):
        self.store = store
        self.sim = Simulation(store)
        self.errors = 0
        from threading import Lock
        self.error_lock = Lock()
        self.slots = BoundedSemaphore(workers)
        self.pool = ThreadPoolExecutor(workers)
        super().__init__(address, Handler)

    def process_request(self, request, address):
        if not self.slots.acquire(False):
            try:
                request.settimeout(.25)
                request.sendall(b"HTTP/1.0 503 Busy\r\nContent-Length: 0\r\n\r\n")
            except OSError:
                pass
            finally:
                self.shutdown_request(request)
            return
        def handle():
            try:
                request.settimeout(5)
                self.finish_request(request,address)
            finally:
                self.shutdown_request(request)
                self.slots.release()
        self.pool.submit(handle)

    def server_close(self):
        self.sim.stop()
        if self.sim.thread:
            self.sim.thread.join()
        super().server_close()
        self.pool.shutdown()


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self, code, obj, mime="application/json"):
        if code >= 400:
            with self.server.error_lock:
                self.server.errors += 1
        data = json.dumps(obj).encode() if mime=="application/json" else obj
        self.send_response(code)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(data)

    def dispatch(self):
        store = self.server.store
        url = urlsplit(self.path)
        q = parse_qs(url.query)
        if self.headers.get("Host") not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}:
            return self.send(403,{"error":"local host required"})
        if self.command=="GET":
            if url.path=="/":
                return self.send(200,Path(__file__).with_name("dashboard.html").read_bytes(),"text/html; charset=utf-8")
            assets={"/ui.js":("ui.js","text/javascript"),"/style.css":("style.css","text/css")}
            if url.path in assets:
                file,mime=assets[url.path]
                return self.send(200,Path(__file__).with_name(file).read_bytes(),mime)
            if url.path=="/summary":
                return self.send(200,dict(**summary(store),http_errors=self.server.errors))
            if url.path=="/simulation":
                return self.send(200,self.server.sim.status())
            if url.path=="/scenarios":
                return self.send(200,SCENARIOS)
            if url.path=="/decisions":
                return self.send(200,{"transitions":TRANSITIONS_JSON,"reasons":REASONS})
            if url.path=="/events":
                return self.send(200,store.events(int(q.get("id",[0])[0])))
            if url.path in ("/quality","/invariants"):
                name="quality.json" if url.path=="/quality" else "invariants.json"
                return self.send(200,json.loads((Path(__file__).resolve().parents[1]/"reports"/name).read_text()))
            if url.path=="/health":
                store.metrics()
                return self.send(200,{"status":"ready"})
            if url.path=="/benchmarks":
                report=Path(__file__).resolve().parents[1]/"reports/benchmark.json"
                return self.send(200,json.loads(report.read_text()))
            if url.path=="/policies":
                return self.send(200,store.policy)
            if url.path=="/metrics":
                return self.send(200,store.metrics())
            if url.path in ("/audits","/reviews","/export"):
                rows=store.history(int(q.get("after",[0])[0]),{k:v[0] for k,v in q.items()},url.path=="/reviews",q.get("order")==["desc"])
                if url.path=="/export":
                    return self.send(200,b"".join(json.dumps(r).encode()+b"\n" for r in rows),"application/x-ndjson")
                return self.send(200,rows)
        if self.command=="POST":
            if self.headers.get_content_type()!="application/json" or self.headers.get("Origin") not in (None,"http://"+self.headers["Host"]):
                return self.send(403,{"error":"local JSON request required"})
            size=int(self.headers.get("Content-Length","-1"))
            if not 0<size<=LIMIT:
                return self.send(413,{"error":"invalid body size"})
            obj=json.loads(self.rfile.read(size))
            if url.path=="/simulation/start":
                return self.send(200,self.server.sim.start(obj))
            if url.path=="/simulation/stop":
                return self.send(200,self.server.sim.stop())
            if url.path=="/decision":
                return self.send(200,store.transition(obj["id"],obj["state"],obj["reason"],obj["expected"]))
            if url.path=="/audits":
                return self.send(200,store.submit(obj))
            if url.path=="/resolve" and isinstance(obj,dict) and type(obj.get("id")) is int:
                return self.send(200,store.resolve(obj["id"]))
        self.send(404,{"error":"unknown resource"})

    def do_GET(self):
        try:
            self.dispatch()
        except Conflict as exc:
            self.send(409,{"error":str(exc)})
        except Invalid as exc:
            self.send(400,{"error":str(exc)})
        except (ValueError,KeyError,RecursionError,OverflowError,TypeError):
            self.send(400,{"error":"invalid input"})
        except sqlite3.Error:
            self.send(503,{"error":"storage unavailable; retry"})
    do_POST=do_GET
