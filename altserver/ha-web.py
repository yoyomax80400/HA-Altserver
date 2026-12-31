#!/usr/bin/env python3
"""Small password-protected control panel for the AltServer HA add-on."""
import base64
import functools
import hmac
import html
import json
import os
import pathlib
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

OPTIONS_FILE = pathlib.Path("/data/options.json")
try:
    OPTIONS = json.loads(OPTIONS_FILE.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError):
    OPTIONS = {}
PASSWORD = str(OPTIONS.get("web_password", ""))
IPA_DIR = pathlib.Path(os.environ.get("ALTSERVER_IPA_DIR", "/app/ipa"))
HOST = "0.0.0.0"
PORT = 8787
MAX_BODY = 64 * 1024

PAGE = r"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AltServer · Home Assistant</title>
<style>
:root{color-scheme:light dark;font-family:system-ui,-apple-system,Segoe UI,sans-serif}
body{max-width:900px;margin:24px auto;padding:0 16px}
h1{font-size:1.6rem} .card{border:1px solid #8886;border-radius:14px;padding:16px;margin:14px 0}
button,select,input{font:inherit;padding:10px;border-radius:8px;border:1px solid #8888;max-width:100%}
button{cursor:pointer;margin:4px 4px 4px 0} label{display:block;margin:10px 0 4px}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#8881;padding:12px;border-radius:8px;min-height:60px}
small{opacity:.75}.danger{color:#d66}
</style>
</head>
<body>
<h1>AltServer</h1>
<p>Serveur de sideloading local · Home Assistant OS</p>
<div class="card">
  <h2>État du serveur</h2>
  <div class="row">
    <button onclick="run('devices')">Détecter les appareils</button>
    <button onclick="run('pairing')">Vérifier le jumelage</button>
    <button onclick="run('anisette')">Diagnostic Anisette</button>
    <button onclick="run('logs')">Journaux AltServer</button>
  </div>
  <pre id="status">Prêt.</pre>
</div>
<div class="card">
  <h2>Installer une IPA</h2>
  <p><small>Dépose le fichier dans le dossier partagé Home Assistant <code>share/</code>, à sa racine.</small></p>
  <label for="ipa">Fichier IPA</label><select id="ipa"></select>
  <label for="apple">Identifiant Apple</label><input id="apple" type="email" autocomplete="username" placeholder="adresse@example.com">
  <label for="apppass">Mot de passe Apple</label><input id="apppass" type="password" autocomplete="current-password">
  <label for="udid">UDID (facultatif)</label><input id="udid" placeholder="Laisser vide pour la sélection automatique">
  <div><button onclick="install()">Installer l'IPA</button></div>
  <p><small>Le mot de passe n'est pas enregistré par cette interface. Il est transmis au processus AltServer pour cette opération.</small></p>
</div>
<div class="card">
  <h2>Renouvellement manuel</h2>
  <button onclick="run('refresh')">Lancer alt-refresh</button>
  <pre id="result">Aucune opération lancée.</pre>
</div>
<script>
async function api(path,body){
  const opts={method:body?'POST':'GET',headers:{}};
  if(body){opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(body);}
  const r=await fetch(path,opts); const data=await r.json();
  if(!r.ok) throw new Error(data.error||r.statusText);
  return data;
}
function show(id,s){document.getElementById(id).textContent=s;}
async function loadIpas(){
  try{const d=await api('./api/ipas');const s=document.getElementById('ipa');s.innerHTML='';
    d.files.forEach(f=>{const o=document.createElement('option');o.value=f;o.textContent=f;s.appendChild(o);});
    if(!d.files.length){const o=document.createElement('option');o.textContent='Aucun IPA dans le partage Home Assistant /share';s.appendChild(o);}
  }catch(e){show('status',e.message);}
}
async function run(action){
  show('result','Opération en cours…');
  try{const d=await api('./api/action',{action});show('result',d.output||'Terminé.');}
  catch(e){show('result','Erreur : '+e.message);}
}
async function install(){
  const file=document.getElementById('ipa').value;
  const apple_id=document.getElementById('apple').value.trim();
  const password=document.getElementById('apppass').value;
  const udid=document.getElementById('udid').value.trim();
  if(!file||!apple_id||!password){show('result','Choisis une IPA et renseigne les identifiants Apple.');return;}
  show('result','Installation en cours… cela peut prendre plusieurs minutes.');
  try{const d=await api('./api/install',{file,apple_id,password,udid});show('result',d.output||'Installation terminée.');}
  catch(e){show('result','Erreur : '+e.message);}
  finally{document.getElementById('apppass').value='';}
}
loadIpas();
</script>
</body></html>"""


def run_command(args, timeout=240):
    env = os.environ.copy()
    env.setdefault("USBMUXD_SOCKET_ADDRESS", "127.0.0.1:27015")
    try:
        p = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=timeout, env=env,
                           check=False)
        return p.returncode, (p.stdout or "").strip()[-16000:]
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", "replace")
        return 124, (str(output) + "\nDélai dépassé.").strip()[-16000:]
    except FileNotFoundError:
        return 127, "Commande absente dans l'image AltServer."


class Handler(BaseHTTPRequestHandler):
    server_version = "HA-AltServer/0.1"

    def log_message(self, fmt, *args):
        # Do not log request bodies or credentials.
        print("[ha-altserver-web] " + (fmt % args))

    def authorized(self):
        # Home Assistant Ingress already authenticates the user. The Supervisor
        # proxy reaches add-ons from 172.30.32.2; do not trigger a second HTTP
        # Basic-auth challenge inside the Ingress iframe.
        if self.client_address[0] in ("172.30.32.2", "::ffff:172.30.32.2"):
            return True
        # Keep Basic authentication for direct LAN access to port 8787.
        header = self.headers.get("Authorization", "")
        if not header.startswith("Basic "):
            return False
        try:
            raw = base64.b64decode(header.split(" ", 1)[1]).decode("utf-8")
            _, supplied = raw.split(":", 1)
        except Exception:
            return False
        return hmac.compare_digest(supplied, PASSWORD)

    def send_json(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > MAX_BODY:
            raise ValueError("Corps de requête invalide.")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        if not self.authorized():
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="AltServer HA"')
            self.end_headers()
            return
        path = urlparse(self.path).path
        if path.endswith("/api/ipas") or path == "/api/ipas":
            files = sorted(p.name for p in IPA_DIR.glob("*.ipa") if p.is_file())
            self.send_json(200, {"files": files})
            return
        if path.endswith("/api/status") or path == "/api/status":
            code, out = run_command(["alt-devices"], timeout=30)
            self.send_json(200, {"returncode": code, "output": out})
            return
        self.send_response(200)
        body = PAGE.encode("utf-8")
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self.authorized():
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="AltServer HA"')
            self.end_headers()
            return
        try:
            payload = self.read_json()
            path = urlparse(self.path).path
            if path.endswith("/api/action") or path == "/api/action":
                action = payload.get("action")
                commands = {
                    "devices": ["alt-devices"],
                    "pairing": ["alt-pair"],
                    "anisette": ["alt-anisette"],
                    "logs": ["alt-logs", "altserver"],
                    "refresh": ["alt-refresh"],
                }
                if action not in commands:
                    self.send_json(400, {"error": "Action inconnue."})
                    return
                code, output = run_command(commands[action], timeout=300)
                self.send_json(200, {"returncode": code, "output": output})
                return
            if path.endswith("/api/install") or path == "/api/install":
                filename = payload.get("file", "")
                apple_id = payload.get("apple_id", "")
                password = payload.get("password", "")
                udid = payload.get("udid", "")
                if not isinstance(filename, str) or pathlib.Path(filename).name != filename or not filename.endswith(".ipa"):
                    self.send_json(400, {"error": "Nom de fichier IPA invalide."})
                    return
                if not (IPA_DIR / filename).is_file():
                    self.send_json(404, {"error": "Fichier IPA introuvable dans le partage."})
                    return
                if not isinstance(apple_id, str) or "@" not in apple_id or not isinstance(password, str) or not password:
                    self.send_json(400, {"error": "Identifiants Apple incomplets."})
                    return
                args = ["alt-install", f"/app/ipa/{filename}", apple_id, password]
                if isinstance(udid, str) and udid.strip():
                    args.append(udid.strip())
                code, output = run_command(args, timeout=600)
                self.send_json(200, {"returncode": code, "output": output})
                return
            self.send_json(404, {"error": "Route inconnue."})
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": str(exc)})
        except Exception as exc:
            self.send_json(500, {"error": "Erreur interne : " + str(exc)})


if __name__ == "__main__":
    if not PASSWORD:
        raise SystemExit("web_password absent : configure le mot de passe dans les options Home Assistant.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
