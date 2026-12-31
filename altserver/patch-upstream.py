#!/usr/bin/env python3
"""Patch the upstream Anisette proxy for LAN use and iOS 27 compatibility."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch-upstream.py PATH_TO_ANISETTE_PROXY")

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
changed = False

# Keep proxy control endpoints private while exposing the Anisette API to the LAN.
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
    print("Patched upstream Anisette proxy: LAN API enabled, admin routes blocked, macOS token normalized")
else:
    print("Anisette compatibility patch already present")
