"""Pequeno painel para trocar a RTX 3060 entre a VM do ComfyUI e a VM do LLM.

Fala com a API do Proxmox com um token que só pode ligar/desligar as VMs 100 e 101.
Variáveis: PVE_URL, PVE_NODE, PVE_TOKEN_ID, PVE_TOKEN_SECRET.
"""
import hmac, http.client, json, os, socket, ssl, threading, time, urllib.request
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

def tentar(f, vezes=3):
    """O host pode estar lento a responder; repete antes de desistir."""
    for n in range(vezes):
        try:
            return f()
        except Exception:
            if n == vezes - 1: raise
            time.sleep(3)

def ram_livre_mb():
    return api("GET", "/nodes/%s/status" % NODE)["memory"]["available"] // 2**20

def switch(target):
    try:
        for name, vmid in VMS.items():
            if name != target and tentar(lambda: status(vmid)) == "running":
                busy["msg"] = "A desligar %s..." % name
                tentar(lambda: api("POST", "/nodes/%s/qemu/%d/status/shutdown?timeout=120&forceStop=1" % (NODE, vmid)))
                for _ in range(80):
                    if tentar(lambda: status(vmid)) == "stopped": break
                    time.sleep(2)
        if target != "off" and status(VMS[target]) != "running":
            # Não ligar a VM se o host não tiver RAM para ela: da última vez o servidor ficou sem resposta.
            precisa = api("GET", "/nodes/%s/qemu/%d/status/current" % (NODE, VMS[target]))["maxmem"] // 2**20 + 1536
            livre = ram_livre_mb()
            if livre < precisa:
                busy["msg"] = "Erro: RAM insuficiente para %s (precisa de %d MB, há %d MB livres)" % (target, precisa, livre)
                return
            busy["msg"] = "A ligar %s..." % target
            api("POST", "/nodes/%s/qemu/%d/status/start" % (NODE, VMS[target]))
        busy["msg"] = ""
    except Exception as e:
        busy["msg"] = "Erro: %s" % e

HEALTH = {"comfyui": "http://10.10.20.101:8188/system_stats", "llm": "http://10.10.20.102:8080/health"}

def ready(name):
    """A VM pode estar ligada e o serviço ainda a arrancar (o LLM demora ~2 min a carregar o modelo)."""
    try:
        with urllib.request.urlopen(HEALTH[name], timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False

def state():
    s = {n: status(v) for n, v in VMS.items()}
    on = [n for n in VMS if s[n] == "running"]
    out = {"gpu": on[0] if on else "nenhuma", "comfyui": s["comfyui"], "llm": s["llm"], "busy": busy["msg"]}
    for n in VMS:
        out[n + "_ready"] = s[n] == "running" and ready(n)
    return out

BESZEL = "http://10.10.20.120:8090"
KUMA = "http://10.10.20.120:3002"
# Monitores que dependem de uma VM de GPU: estarem em baixo com a VM desligada é normal.
OPCIONAIS = {"Chat (Open WebUI)": "llm", "ComfyUI": "comfyui", "Fooocus": "comfyui"}

def getjson(url, data=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers=dict({"Content-Type": "application/json"}, **(headers or {})))
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.load(r)

def resumo():
    """Resumo compacto para a notificação do telemóvel: host (Beszel), serviços (Uptime Kuma) e GPU."""
    out = {}
    try:
        tok = getjson(BESZEL + "/api/collections/_superusers/auth-with-password",
                      {"identity": os.environ.get("BESZEL_USER", "admin@homelab.local"),
                       "password": os.environ.get("HOMEPAGE_VAR_BESZEL_PW", "")})["token"]
        sysid = os.environ.get("BESZEL_SYSTEM", "jj7d6yz8kz3nduf")
        i = getjson(BESZEL + "/api/collections/systems/records/" + sysid, headers={"Authorization": tok})["info"]
        out.update(cpu=round(i.get("cpu", 0)), ram=round(i.get("mp", 0)), disco=round(i.get("dp", 0)),
                   temp=i.get("dt"), uptime_h=round(i.get("u", 0) / 3600))
    except Exception as e:
        out["erro_host"] = str(e)
    try:
        s = state()
        out.update(gpu=s["gpu"], llm_pronto=s["llm_ready"], comfyui_pronto=s["comfyui_ready"], ocupado=s["busy"])
    except Exception as e:
        s = {}
        out["erro_gpu"] = str(e)
    try:
        page = getjson(KUMA + "/api/status-page/homelab")
        beats = getjson(KUMA + "/api/status-page/heartbeat/homelab")["heartbeatList"]
        total, abaixo = 0, []
        for g in page["publicGroupList"]:
            for m in g["monitorList"]:
                vm = OPCIONAIS.get(m["name"])
                if vm and s.get(vm) != "running":
                    continue
                total += 1
                hb = beats.get(str(m["id"])) or []
                if hb and hb[-1]["status"] != 1:
                    abaixo.append(m["name"])
        out.update(servicos=total, em_baixo=abaixo)
    except Exception as e:
        out["erro_kuma"] = str(e)
    return out

PAGE = """<!doctype html><html lang=pt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>GPU · Homelab</title>
<style>
:root{--bg:#0e0f11;--card:#16181b;--line:#24272c;--line2:#3a3f46;--text:#e4e4e7;--muted:#8b9099;--ok:#22c55e;--warn:#eab308;--off:#52525b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:760px;margin:56px auto;padding:0 20px}
header{display:flex;align-items:baseline;justify-content:space-between;border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:20px}
h1{font-size:18px;font-weight:600;margin:0}
.sub{color:var(--muted);font-size:13px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(max-width:620px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:18px;display:flex;flex-direction:column;gap:18px}
.card.active{border-color:var(--line2)}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
.name{font-weight:600}
.desc{color:var(--muted);font-size:13px}
.state{display:flex;align-items:center;gap:7px;font-size:13px;color:var(--muted);white-space:nowrap}
.dot{width:8px;height:8px;border-radius:50%;background:var(--off)}
.dot.ok{background:var(--ok)}.dot.warn{background:var(--warn)}
.actions{display:flex;gap:8px;margin-top:auto}
button,.open{font:inherit;font-size:14px;border-radius:6px;padding:7px 14px;cursor:pointer;border:1px solid var(--line2);background:transparent;color:var(--text);text-decoration:none}
button.primary{background:var(--text);color:var(--bg);border-color:var(--text);font-weight:500}
button:disabled{opacity:.45;cursor:default}
button:not(:disabled):hover,.open:hover{border-color:var(--muted)}
.open[hidden]{display:none}
footer{margin-top:20px;display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:13px}
</style>
<main>
<header><h1>RTX 3060</h1><span class=sub id=gpu>&hellip;</span></header>
<div class=grid>
 <section class=card id=c-comfyui>
  <div class=top><div><div class=name>ComfyUI</div><div class=desc>Gerar imagens &middot; VM 100</div></div>
  <div class=state><span class=dot></span><span class=lbl>&hellip;</span></div></div>
  <div class=actions><button data-t=comfyui>Usar a GPU aqui</button><a class=open href="{comfyui}" target=_blank hidden>Abrir</a></div>
 </section>
 <section class=card id=c-llm>
  <div class=top><div><div class=name>LLM &middot; Open WebUI</div><div class=desc>Chat e c&oacute;digo (Qwen4) &middot; VM 101</div></div>
  <div class=state><span class=dot></span><span class=lbl>&hellip;</span></div></div>
  <div class=actions><button data-t=llm>Usar a GPU aqui</button><a class=open href="{llm}" target=_blank hidden>Abrir</a></div>
 </section>
</div>
<footer><span id=msg></span><button data-t=off>Desligar as duas</button></footer>
</main>
<script>
const q=s=>document.querySelector(s);
async function upd(){
 let j; try{j=await (await fetch('api/status')).json()}catch(e){q('#msg').textContent='Sem liga\\u00e7\\u00e3o ao painel';return}
 const busy=!!j.busy&&!j.busy.startsWith('Erro');
 q('#gpu').textContent=j.gpu=='nenhuma'?'Livre':'Em uso: '+(j.gpu=='llm'?'LLM':'ComfyUI');
 q('#msg').textContent=j.busy||'';
 for(const k of ['comfyui','llm']){
  const c=q('#c-'+k),on=j[k]=='running',rd=j[k+'_ready'];
  c.classList.toggle('active',on);
  c.querySelector('.dot').className='dot'+(rd?' ok':on?' warn':'');
  c.querySelector('.lbl').textContent=rd?'Pronto':on?(k=='llm'?'A carregar o modelo':'A arrancar'):'Desligada';
  const b=c.querySelector('button');b.disabled=on||busy;b.className=on?'':'primary';b.textContent=on?'Em uso':'Usar a GPU aqui';
  c.querySelector('.open').hidden=!rd;
 }
 q('footer button').disabled=busy||(j.comfyui!='running'&&j.llm!='running');
}
document.addEventListener('click',async e=>{const t=e.target.dataset&&e.target.dataset.t;if(!t||e.target.disabled)return;
 if(t=='off'&&!confirm('Desligar as duas VMs?'))return;
 e.target.disabled=true;await fetch('api/switch/'+t,{method:'POST'});upd()});
upd();setInterval(upd,3000);
</script>"""

# Página de links para quem entra por túnel SSH (telemóvel ou PC fora da rede 10.10.20.x):
# cada serviço fica em localhost:<porta> do próprio aparelho.
TUNNEL_LINKS = [(3000, "Homepage"), (8099, "Trocar GPU"), (8188, "ComfyUI"), (3010, "Chat (Open WebUI)"),
                (8096, "Jellyfin"), (2283, "Immich"), (5055, "Seerr"), (3001, "Vane (pesquisa IA)"),
                (3002, "Uptime Kuma")]
LINKS_PAGE = """<!doctype html><html lang=pt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Homelab (t&uacute;nel)</title>
<style>body{margin:0;background:#0e0f11;color:#e4e4e7;font:16px/1.4 ui-sans-serif,system-ui,sans-serif;padding:24px;max-width:560px;margin:auto}
h1{font-size:18px;font-weight:600;margin:8px 0 16px}
a{display:flex;justify-content:space-between;align-items:center;background:#16181b;border:1px solid #24272c;border-radius:8px;padding:14px 16px;margin:8px 0;color:#e4e4e7;text-decoration:none}
a:hover{border-color:#3a3f46}small{color:#8b9099;font-size:12px}</style>
<h1>Homelab</h1>%s""" % "".join(
    "<a href='http://localhost:%d'>%s<small>localhost:%d</small></a>" % (p, n, p) for p, n in TUNNEL_LINKS)


# ---------------------------------------------------------------------------
# Ligar e desligar serviços Docker do contentor "media" (página /servicos, embutida na homepage).
# Precisa do socket do Docker montado em /var/run/docker.sock. Só mexe nos contentores desta lista;
# a homepage e este painel não aparecem, para não se desligarem a si próprios.
# Em cada serviço, os contentores estão pela ordem de arranque (bases de dados primeiro);
# para desligar usa-se a ordem inversa.
SERVICOS = [
    ("Media", [("Jellyfin", ["jellyfin"]),
               ("Immich", ["immich_postgres", "immich_redis", "immich_machine_learning", "immich_server"]),
               ("Seerr", ["seerr"]), ("Sonarr", ["sonarr"]), ("Radarr", ["radarr"]),
               ("Prowlarr", ["flaresolverr", "prowlarr"]), ("Bazarr", ["bazarr"]),
               ("qBittorrent", ["qbittorrent"]), ("Tdarr", ["tdarr"])]),
    ("IA", [("SearXNG", ["searxng-valkey", "searxng"]), ("Vane", ["vane"]), ("AnythingLLM", ["anythingllm"]),
            ("Kokoro", ["kokoro"]), ("Whisper", ["speaches"])]),
    ("Sistema", [("Beszel", ["beszel"]), ("Scrutiny", ["scrutiny-influx", "scrutiny"]),
                 ("Uptime Kuma", ["uptime-kuma"])]),
    ("Casa", [("InvenTree", ["inventree-db", "inventree-cache", "inventree-server", "inventree-worker", "inventree-proxy"]),
              ("Ghostfolio", ["ghostfolio-db", "ghostfolio-redis", "ghostfolio"]),
              ("Monica", ["monica-db", "monica"]), ("HomeBox", ["homebox"]),
              ("Spoolman", ["spoolman"]), ("LubeLogger", ["lubelogger"])]),
    ("Ferramentas", [("NetBox", ["netbox-postgres-1", "netbox-redis-1", "netbox-redis-cache-1",
                                 "netbox-netbox-1", "netbox-netbox-worker-1"]),
                     ("Stirling-PDF", ["stirling-pdf"]), ("IT-Tools", ["it-tools"]), ("CyberChef", ["cyberchef"])]),
]
SERV = {n.lower().replace(" ", "-"): (n, cs) for _, lst in SERVICOS for n, cs in lst}
ocupado = {}   # slug -> "A ligar..." / "A desligar..." / "Erro: ..."

class _DockerConn(http.client.HTTPConnection):
    def __init__(self): super().__init__("docker", timeout=120)
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(120); self.sock.connect("/var/run/docker.sock")

def docker(method, path):
    c = _DockerConn(); c.request(method, path); r = c.getresponse(); b = r.read(); c.close()
    if r.status >= 400 and r.status != 304:
        raise RuntimeError("Docker %s %s: %s" % (method, path, b[:200].decode(errors="replace")))
    return json.loads(b) if b.strip().startswith((b"[", b"{")) else None

def servicos_estado():
    try:
        estados = {c["Names"][0].lstrip("/"): c["State"] for c in docker("GET", "/containers/json?all=1")}
    except Exception as e:
        return {"erro": str(e), "grupos": []}
    grupos = []
    for g, lst in SERVICOS:
        itens = []
        for n, cs in lst:
            slug = n.lower().replace(" ", "-")
            a_correr = sum(estados.get(c) == "running" for c in cs)
            if not any(c in estados for c in cs): e = "ausente"
            elif a_correr == len(cs): e = "ligado"
            elif a_correr == 0: e = "desligado"
            else: e = "parcial"
            itens.append({"id": slug, "nome": n, "estado": e, "ocupado": ocupado.get(slug, "")})
        grupos.append({"grupo": g, "servicos": itens})
    return {"grupos": grupos}

def servico_acao(slug, acao):
    n, cs = SERV[slug]
    try:
        if acao == "ligar":
            for c in cs: docker("POST", "/containers/%s/start" % c)
        else:
            for c in reversed(cs): docker("POST", "/containers/%s/stop?t=30" % c)
        ocupado.pop(slug, None)
    except Exception as e:
        ocupado[slug] = "Erro: %s" % e

SERV_PAGE = """<!doctype html><html lang=pt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Serviços</title>
<style>
:root{--bg:#0e0f11;--card:#16181b;--line:#24272c;--line2:#3a3f46;--text:#e4e4e7;--muted:#8b9099;--ok:#4ade80;--off:#6b7280;--warn:#fbbf24;--err:#f87171}
body{margin:0;background:transparent;color:var(--text);font:14px/1.35 ui-sans-serif,system-ui,sans-serif}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px 18px;padding:4px 2px}
h2{grid-column:1/-1;font-size:12px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin:10px 0 2px}
.s{display:flex;align-items:center;gap:8px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:6px 8px}
.d{width:8px;height:8px;border-radius:50%;flex:none;background:var(--off)}
.ligado .d{background:var(--ok)}.parcial .d{background:var(--warn)}.ausente .d{background:var(--err)}
.n{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.n small{display:block;color:var(--muted);font-size:11px}
button{background:transparent;color:var(--text);border:1px solid var(--line2);border-radius:6px;padding:3px 10px;font:inherit;font-size:12px;cursor:pointer}
button:hover{border-color:var(--text)}button:disabled{opacity:.4;cursor:default}
#e{color:var(--err);font-size:12px}
</style>
<div id=e></div><div class=g id=g></div>
<script>
const T={ligado:"a correr",desligado:"parado",parcial:"incompleto",ausente:"não instalado"};
async function carregar(){
  try{
    const r=await (await fetch("api/servicos")).json();
    document.getElementById("e").textContent=r.erro||"";
    let h="";
    for(const g of r.grupos){
      h+="<h2>"+g.grupo+"</h2>";
      for(const s of g.servicos){
        const liga=s.estado!=="ligado", ac=liga?"ligar":"desligar";
        const sub=s.ocupado||T[s.estado];
        h+=`<div class="s ${s.estado}"><span class=d></span><span class=n>${s.nome}<small>${sub}</small></span>`+
           `<button ${s.ocupado&&!s.ocupado.startsWith("Erro")||s.estado==="ausente"?"disabled":""} onclick="acao('${s.id}','${ac}',this)">${liga?"Ligar":"Desligar"}</button></div>`;
      }
    }
    document.getElementById("g").innerHTML=h;
  }catch(x){document.getElementById("e").textContent="Sem ligação ao painel."}
}
async function acao(id,ac,b){
  if(ac==="desligar"&&!confirm("Desligar "+b.parentNode.querySelector(".n").firstChild.textContent+"?"))return;
  b.disabled=true;await fetch("api/servicos/"+id+"/"+ac,{method:"POST"});carregar();
}
carregar();setInterval(carregar,4000);
</script>"""

class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        b = body.encode(); self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/api/status"):
            try: self.send(200, json.dumps(state()))
            except Exception as e: self.send(502, json.dumps({"gpu": "erro", "busy": str(e)}))
        elif self.path.startswith("/api/resumo"):
            self.send(200, json.dumps(resumo(), ensure_ascii=False))
        elif self.path.startswith("/links"):
            self.send(200, LINKS_PAGE, "text/html")
        elif self.path.startswith("/api/servicos"):
            self.send(200, json.dumps(servicos_estado(), ensure_ascii=False))
        elif self.path.startswith("/servicos"):
            self.send(200, SERV_PAGE, "text/html")
        else: self.send(200, PAGE.replace("{comfyui}", LINKS["comfyui"]).replace("{llm}", LINKS["llm"]), "text/html")
    def do_POST(self):
        if self.path.startswith("/api/servicos/"):
            partes = self.path.split("/")          # ["", "api", "servicos", slug, acao]
            if len(partes) != 5 or partes[3] not in SERV or partes[4] not in ("ligar", "desligar"):
                return self.send(404, "{}")
            slug, acao = partes[3], partes[4]
            if ocupado.get(slug, "").startswith("A "):
                return self.send(409, json.dumps({"ocupado": ocupado[slug]}))
            ocupado[slug] = "A ligar..." if acao == "ligar" else "A desligar..."
            threading.Thread(target=servico_acao, args=(slug, acao), daemon=True).start()
            return self.send(202, json.dumps({"ok": True}))
        t = self.path.rsplit("/", 1)[-1]
        if not self.path.startswith("/api/switch/") or t not in ("comfyui", "llm", "off"):
            return self.send(404, "{}")
        if busy["msg"] and not busy["msg"].startswith("Erro"):
            return self.send(409, json.dumps({"busy": busy["msg"]}))
        busy["msg"] = "A trocar..."
        threading.Thread(target=switch, args=(t,), daemon=True).start()
        self.send(202, json.dumps({"ok": True}))
    def log_message(self, *a): pass

class Telemovel(H):
    """Porta 8098: a mesma API, mas só com a chave. O host reencaminha para aqui a porta 8099
    do IP Wi-Fi (192.168.1.245), para os widgets do telemóvel funcionarem em casa sem túnel."""
    def autorizado(self):
        chave = os.environ.get("PHONE_TOKEN", "")
        if chave and hmac.compare_digest(self.headers.get("X-Homelab-Token", ""), chave):
            return True
        self.send(401, json.dumps({"erro": "chave em falta ou errada"}))
        return False
    def do_GET(self):
        if self.path.startswith(("/api/status", "/api/resumo")) and self.autorizado():
            H.do_GET(self)
        elif not self.path.startswith(("/api/status", "/api/resumo")):
            self.send(404, "{}")
    def do_POST(self):
        if self.autorizado():
            H.do_POST(self)

threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", 8098), Telemovel).serve_forever, daemon=True).start()
ThreadingHTTPServer(("0.0.0.0", 8099), H).serve_forever()
