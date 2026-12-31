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
