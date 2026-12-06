import os,threading,tempfile,subprocess,pathlib,json,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
from src.store import Store
from src.engine import load_policy
from src.web import Server,Handler
done=threading.Event()
results=[]
class TestHandler(Handler):
    def dispatch(self):
        if self.path=="/ui.js":
            return self.send(200,pathlib.Path("src/ui.js").read_bytes()+b"\n"+pathlib.Path("tools/browser-smoke.js").read_bytes(),"text/javascript")
        if self.path=="/smoke-result":
            results.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send(200,{})
            done.set()
            return
        super().dispatch()
with tempfile.TemporaryDirectory() as t,Server(("127.0.0.1",0),Store(pathlib.Path(t)/"db",load_policy())) as srv:
    srv.RequestHandlerClass=TestHandler
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{srv.server_port}/"
    if len(sys.argv)>1:
        proc=subprocess.Popen([sys.argv[1],url])
    else:
        import webbrowser
        proc=None
        print("Open the temporary browser test at",url,flush=True)
        webbrowser.open(url)
    try:
        print("smoke",done.wait(90),results,flush=True)
        if results and results[0]["ok"]: pathlib.Path("reports/browser.json").write_text(json.dumps(results[0],indent=2))
    finally:
        if proc:
            proc.terminate()
        srv.shutdown()
    sys.exit(not results or not results[0]["ok"])
