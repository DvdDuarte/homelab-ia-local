"""Pequeno painel para trocar a RTX 3060 entre a VM do ComfyUI e a VM do LLM.

Fala com a API do Proxmox com um token que só pode ligar/desligar as VMs 100 e 101.
Variáveis: PVE_URL, PVE_NODE, PVE_TOKEN_ID, PVE_TOKEN_SECRET.
"""
import json, os, ssl, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PVE = os.environ.get("PVE_URL", "https://10.10.20.100:8006").rstrip("/")
NODE = os.environ.get("PVE_NODE", "pve")
TOKEN = "PVEAPIToken=%s=%s" % (os.environ.get("PVE_TOKEN_ID", ""), os.environ.get("PVE_TOKEN_SECRET", ""))
VMS = {"comfyui": 100, "llm": 101}
LINKS = {"comfyui": "http://10.10.20.101:8188", "llm": "http://10.10.20.102:3000"}
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE  # certificado autoassinado do Proxmox
busy = {"msg": ""}

def api(method, path):
    req = urllib.request.Request(PVE + "/api2/json" + path, method=method, headers={"Authorization": TOKEN})
    with urllib.request.urlopen(req, context=CTX, timeout=15) as r:
        return json.load(r)["data"]

def status(vmid):
    return api("GET", "/nodes/%s/qemu/%d/status/current" % (NODE, vmid))["status"]

def switch(target):
    try:
        for name, vmid in VMS.items():
            if name != target and status(vmid) == "running":
                busy["msg"] = "A desligar %s..." % name
                api("POST", "/nodes/%s/qemu/%d/status/shutdown?timeout=120&forceStop=1" % (NODE, vmid))
                for _ in range(80):
                    if status(vmid) == "stopped": break
                    time.sleep(2)
        if target != "off" and status(VMS[target]) != "running":
            busy["msg"] = "A ligar %s..." % target
            api("POST", "/nodes/%s/qemu/%d/status/start" % (NODE, VMS[target]))
        busy["msg"] = ""
    except Exception as e:
        busy["msg"] = "Erro: %s" % e

def state():
    s = {n: status(v) for n, v in VMS.items()}
    on = [n for n in VMS if s[n] == "running"]
    return {"gpu": on[0] if on else "nenhuma", "comfyui": s["comfyui"], "llm": s["llm"], "busy": busy["msg"]}

PAGE = """<!doctype html><html lang=pt><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>GPU</title><style>body{font-family:system-ui;background:#0f172a;color:#e2e8f0;max-width:520px;margin:40px auto;padding:0 16px}
button{font-size:18px;padding:14px;margin:6px 0;width:100%;border:0;border-radius:10px;background:#334155;color:#fff;cursor:pointer}
button.on{background:#16a34a}a{color:#93c5fd}#s{margin:16px 0;font-size:15px;color:#94a3b8}</style>
<h1>RTX 3060</h1><div id=s>…</div>
<button id=comfyui onclick="go('comfyui')">Imagens: ComfyUI (VM 100)</button>
<button id=llm onclick="go('llm')">Chat e código: LLM (VM 101)</button>
<button onclick="go('off')">Desligar as duas</button>
<p>Abrir: <a href="{comfyui}">ComfyUI</a> · <a href="{llm}">Chat (Open WebUI)</a></p>
<script>
async function upd(){const r=await fetch('api/status');const j=await r.json();
document.getElementById('s').textContent=j.busy||('GPU em: '+j.gpu+(j.gpu=='llm'?' (o modelo demora ~2 min a carregar)':''));
for(const k of ['comfyui','llm'])document.getElementById(k).className=j[k]=='running'?'on':'';}
async function go(t){await fetch('api/switch/'+t,{method:'POST'});upd();}
upd();setInterval(upd,3000);</script>"""

class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        b = body.encode(); self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/api/status"):
            try: self.send(200, json.dumps(state()))
            except Exception as e: self.send(502, json.dumps({"gpu": "erro", "busy": str(e)}))
        else: self.send(200, PAGE.replace("{comfyui}", LINKS["comfyui"]).replace("{llm}", LINKS["llm"]), "text/html")
    def do_POST(self):
        t = self.path.rsplit("/", 1)[-1]
        if not self.path.startswith("/api/switch/") or t not in ("comfyui", "llm", "off"):
            return self.send(404, "{}")
        if busy["msg"] and not busy["msg"].startswith("Erro"):
            return self.send(409, json.dumps({"busy": busy["msg"]}))
        busy["msg"] = "A trocar..."
        threading.Thread(target=switch, args=(t,), daemon=True).start()
        self.send(202, json.dumps({"ok": True}))
    def log_message(self, *a): pass

ThreadingHTTPServer(("0.0.0.0", 8099), H).serve_forever()
