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

websocket_anchor = '    def do_GET(self):\n        self._handle("GET")\n'
websocket_methods = (
    "    def _proxy_local_provisioning_websocket(self):\n"
    "        upstream = None\n"
    "        response_sent = False\n"
    "        try:\n"
    "            key = self.headers.get(\"Sec-WebSocket-Key\", \"\").strip()\n"
    "            version = self.headers.get(\"Sec-WebSocket-Version\", \"13\").strip()\n"
    "            if not key:\n"
    "                return self._json({\"error\": \"missing Sec-WebSocket-Key\"}, 400)\n"
    "            request_lines = [\n"
    "                \"GET %s HTTP/1.1\" % self.path,\n"
    "                \"Host: 127.0.0.1:6969\",\n"
    "                \"Connection: Upgrade\",\n"
    "                \"Upgrade: websocket\",\n"
    "                \"Sec-WebSocket-Key: %s\" % key,\n"
    "                \"Sec-WebSocket-Version: %s\" % version,\n"
    "            ]\n"
    "            for header in (\"Sec-WebSocket-Protocol\", \"Sec-WebSocket-Extensions\", \"Origin\", \"User-Agent\"):\n"
    "                value = self.headers.get(header)\n"
    "                if value:\n"
    "                    request_lines.append(\"%s: %s\" % (header, value))\n"
    "            upstream = socket.create_connection((\"127.0.0.1\", 6969), timeout=12)\n"
    "            request = \"\\r\\n\".join(request_lines) + \"\\r\\n\\r\\n\"\n"
    "            upstream.sendall(request.encode(\"latin-1\"))\n"
    "            handshake = bytearray()\n"
    "            while not handshake.endswith(b\"\\r\\n\\r\\n\"):\n"
    "                part = upstream.recv(1)\n"
    "                if not part:\n"
    "                    raise ConnectionError(\"native Anisette server closed during WebSocket handshake\")\n"
    "                handshake.extend(part)\n"
    "                if len(handshake) > 65536:\n"
    "                    raise ConnectionError(\"native Anisette WebSocket handshake headers too large\")\n"
    "            self.connection.sendall(handshake)\n"
    "            response_sent = True\n"
    "            self.close_connection = True\n"
    "            status_line = bytes(handshake).split(b\"\\r\\n\", 1)[0]\n"
    "            if b\" 101 \" not in status_line:\n"
    "                # Relay an HTTP error response body, then close the client connection.\n"
    "                upstream.settimeout(2)\n"
    "                while True:\n"
    "                    try:\n"
    "                        chunk = upstream.recv(65536)\n"
    "                    except socket.timeout:\n"
    "                        break\n"
    "                    if not chunk:\n"
    "                        break\n"
    "                    self.connection.sendall(chunk)\n"
    "                return\n"
    "            upstream.settimeout(None)\n"
    "            self.connection.settimeout(None)\n"
    "            # A WebSocket is a bidirectional, long-lived stream. Relay bytes\n"
    "            # unchanged so masking, control frames and session state stay intact.\n"
    "            while True:\n"
    "                readable, _, _ = select.select([self.connection, upstream], [], [], 300)\n"
    "                if not readable:\n"
    "                    break\n"
    "                for source_socket in readable:\n"
    "                    chunk = source_socket.recv(65536)\n"
    "                    if not chunk:\n"
    "                        return\n"
    "                    target_socket = upstream if source_socket is self.connection else self.connection\n"
    "                    target_socket.sendall(chunk)\n"
    "        except Exception as exc:\n"
    "            if not response_sent:\n"
    "                return self._json({\"error\": \"local provisioning WebSocket unavailable\", \"detail\": str(exc)}, 502)\n"
    "            log(\"provisioning WebSocket relay closed: %s\" % exc)\n"
    "        finally:\n"
    "            if upstream is not None:\n"
    "                try:\n"
    "                    upstream.close()\n"
    "                except Exception:\n"
    "                    pass\n"
    "\n"
    "    def do_GET(self):\n"
    "        if self.path.split(\"?\", 1)[0] == \"/v3/provisioning_session\" and self.headers.get(\"Upgrade\", \"\").lower() == \"websocket\":\n"
    "            return self._proxy_local_provisioning_websocket()\n"
    "        self._handle(\"GET\")\n"
)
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
