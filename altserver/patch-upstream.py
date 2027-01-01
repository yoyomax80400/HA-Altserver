#!/usr/bin/env python3
"""Patch the upstream Anisette proxy for LAN use, SideStore and iOS 27 compatibility."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch-upstream.py PATH_TO_ANISETTE_PROXY")

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
changed = False

# Keep proxy control endpoints private while exposing the Anisette API and SideStore catalog to the LAN.
anchor = "        # ---- 控制端点 ----\n"
guard = (
    "        # AltStore clients on the LAN may use the Anisette API, but the "
    "proxy management API stays loopback-only.\n"
    "        if base.startswith(\"/_\") and self.client_address[0] not in "
    "(\"127.0.0.1\", \"::1\"):\n"
    "            return self._json({\"error\": \"forbidden\"}, 403)\n\n"
)
if guard not in source:
    if source.count(anchor) != 1:
        raise SystemExit("Expected upstream Anisette proxy control-route marker exactly once; upstream changed")
    source = source.replace(anchor, guard + anchor, 1)
    changed = True

# SideStore expects a server catalog JSON. Generate it locally from the Host header
# used by the requesting iPhone, so the LAN address is never committed to GitHub.
catalog_route = (
    "        # Private SideStore catalog; use the exact host:port used to fetch this file.\n"
    "        if base == \"/sidestore-servers.json\":\n"
    "            host = self.headers.get(\"Host\", \"\").strip()\n"
    "            allowed = \"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-:[]\"\n"
    "            if not host or any(ch not in allowed for ch in host):\n"
    "                return self._json({\"error\": \"invalid host\"}, 400)\n"
    "            return self._json({\"servers\": [{\"name\": \"Home Assistant\", \"address\": \"http://\" + host}]})\n\n"
)
if catalog_route not in source:
    if source.count(anchor) != 1:
        raise SystemExit("Expected upstream Anisette proxy catalog marker exactly once; upstream changed")
    source = source.replace(anchor, catalog_route + anchor, 1)
    changed = True


# Prefer the nythepegasus Mac ADI backend for SideStore 0.7.0. Reports from
# December 2026 show the SideStore New backend returning ADI -45061 because
# its emulator ADIB bundle has no usable account. Keep other upstreams as
# failover candidates, but make npeg the automatic first choice.
priority_anchor = '''    if not any(s["name"] == "local" for s in cfg["servers"]):
        cfg["servers"].append(dict(LOCAL_ENTRY))

    for server in cfg["servers"]:
        if server.get("name") == "jkcoxson-mac":
            server["priority"] = 1
        elif server.get("name") == "sidestore-new":
            server["priority"] = 2
        elif server.get("name") == "npeg":
            server["priority"] = 100

    return cfg
'''
priority_replacement = '''    if not any(s["name"] == "local" for s in cfg["servers"]):
        cfg["servers"].append(dict(LOCAL_ENTRY))

    for server in cfg["servers"]:
        if server.get("name") == "npeg":
            server["priority"] = 1
        elif server.get("name") == "sidestore-new":
            server["priority"] = 100

    return cfg
'''
if priority_replacement not in source:
    if source.count(priority_anchor) != 1:
        raise SystemExit("Expected upstream load_conf priority marker exactly once; upstream changed")
    source = source.replace(priority_anchor, priority_replacement, 1)
    changed = True


# SideStore's first remote sign-in provisions a device ADI identity over a
# WebSocket at /v3/provisioning_session. The external header providers do not
# implement this stateful session; terminate it against the native Anisette v3
# server bundled inside this container (127.0.0.1:6969).
imports_anchor = "import json\n"
imports_replacement = "import json\nimport select\nimport socket\n"
if "import select\n" not in source:
    if source.count(imports_anchor) != 1:
        raise SystemExit("Expected upstream import marker exactly once; upstream changed")
    source = source.replace(imports_anchor, imports_replacement, 1)
    changed = True

if "import urllib.parse\n" not in source:
    if source.count(imports_anchor) != 1:
        raise SystemExit("Expected upstream JSON import marker exactly once; upstream changed")
    source = source.replace(imports_anchor, imports_anchor + "import urllib.parse\\n", 1)
    changed = True

websocket_anchor = '    def do_GET(self):\n        self._handle("GET")\n'
websocket_anchor = '    def do_GET(self):\n        self._handle("GET")\n'
websocket_methods = r'''    def _proxy_upstream_provisioning_websocket(self):
        upstream = None
        response_sent = False
        upstream_name = "unknown"
        try:
            key = self.headers.get("Sec-WebSocket-Key", "").strip()
            version = self.headers.get("Sec-WebSocket-Version", "13").strip()
            if not key:
                return self._json({"error": "missing Sec-WebSocket-Key"}, 400)
            with LOCK:
                if not REG.current_url:
                    REG.refresh_servers()
                    pick_best_locked(time.time(), "websocket")
                base_url = REG.current_url
                upstream_name = REG.current
            if not base_url:
                raise RuntimeError("no Anisette upstream is currently selected")
            parsed = urllib.parse.urlsplit(base_url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                raise RuntimeError("invalid selected Anisette upstream URL")
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            host_header = parsed.hostname
            if parsed.port:
                host_header = "%s:%d" % (parsed.hostname, parsed.port)
            request_path = (parsed.path.rstrip("/") + self.path) or self.path
            raw_socket = socket.create_connection((parsed.hostname, port), timeout=12)
            if parsed.scheme == "https":
                upstream = SSL_CTX.wrap_socket(raw_socket, server_hostname=parsed.hostname)
            else:
                upstream = raw_socket
            request_lines = [
                "GET %s HTTP/1.1" % request_path,
                "Host: %s" % host_header,
                "Connection: Upgrade",
                "Upgrade: websocket",
                "Sec-WebSocket-Key: %s" % key,
                "Sec-WebSocket-Version: %s" % version,
            ]
            for header in (
                "Sec-WebSocket-Protocol", "Sec-WebSocket-Extensions",
                "Origin", "User-Agent", "Authorization", "Cookie",
                "Accept", "Accept-Language", "Cache-Control", "Pragma"
            ):
                value = self.headers.get(header)
                if value:
                    request_lines.append("%s: %s" % (header, value))
            upstream.sendall(("\r\n".join(request_lines) + "\r\n\r\n").encode("latin-1"))
            handshake = bytearray()
            while not handshake.endswith(b"\r\n\r\n"):
                part = upstream.recv(1)
                if not part:
                    raise ConnectionError("selected Anisette backend closed during WebSocket handshake")
                handshake.extend(part)
                if len(handshake) > 65536:
                    raise ConnectionError("upstream WebSocket handshake headers too large")
            self.connection.sendall(handshake)
            response_sent = True
            self.close_connection = True
            status_line = bytes(handshake).split(b"\r\n", 1)[0]
            if b" 101 " not in status_line:
                upstream.settimeout(2)
                while True:
                    try:
                        chunk = upstream.recv(65536)
                    except socket.timeout:
                        break
                    if not chunk:
                        break
                    self.connection.sendall(chunk)
                log("provisioning WebSocket rejected by upstream %s: %s" %
                    (upstream_name, status_line.decode("latin-1", "replace")))
                return
            upstream.settimeout(None)
            self.connection.settimeout(None)
            log("provisioning WebSocket connected to selected upstream %s" % upstream_name)
            while True:
                readable, _, _ = select.select([self.connection, upstream], [], [], 300)
                if not readable:
                    break
                for source_socket in readable:
                    chunk = source_socket.recv(65536)
                    if not chunk:
                        return
                    target_socket = upstream if source_socket is self.connection else self.connection
                    target_socket.sendall(chunk)
        except Exception as exc:
            if not response_sent:
                return self._json(
                    {"error": "upstream provisioning WebSocket unavailable",
                     "detail": str(exc), "upstream": upstream_name}, 502
                )
            log("provisioning WebSocket relay to %s closed: %s" % (upstream_name, exc))
        finally:
            if upstream is not None:
                try:
                    upstream.close()
                except Exception:
                    pass

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/v3/provisioning_session" and self.headers.get("Upgrade", "").lower() == "websocket":
            return self._proxy_upstream_provisioning_websocket()
        self._handle("GET")
'''

if websocket_methods not in source:
    if source.count(websocket_anchor) != 1:
        raise SystemExit("Expected upstream GET handler marker exactly once; upstream changed")
    source = source.replace(websocket_anchor, websocket_methods, 1)
    changed = True

# Apple GrandSlam returns HTTP 503 for affected iOS 27 sign-ins when the
# X-MMe-Client-Info OS token is spelled "macOS;". Change only this token.
# Preserve the server-selected Mac model, OS version, build, AuthKit suffix,
# and all other Anisette fields.
response_anchor = "        self.send_response(code)\n        for k, v in hdrs.items():\n"
rewrite = (
    '        if data and (base == "/" or base.startswith("/v3/")):\n'
    '            try:\n'
    '                obj = json.loads(data.decode("utf-8"))\n'
    '                client_info = obj.get("X-MMe-Client-Info")\n'
    '                if isinstance(client_info, str) and "<macOS;" in client_info:\n'
    '                    obj["X-MMe-Client-Info"] = client_info.replace("<macOS;", "<Mac OS X;")\n'
    '                    data = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")\n'
    '            except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):\n'
    '                pass\n'
)
if rewrite not in source:
    if source.count(response_anchor) != 1:
        raise SystemExit("Expected upstream Anisette proxy response marker exactly once; upstream changed")
    source = source.replace(response_anchor, rewrite + response_anchor, 1)
    changed = True

if changed:
    path.write_text(source, encoding="utf-8")
    print("Patched upstream Anisette proxy: LAN API, private SideStore catalog, admin protection, iOS 27 compatibility")
else:
    print("Anisette compatibility patch already present")
