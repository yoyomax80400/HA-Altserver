#!/usr/bin/env python3
"""Patch upstream Anisette proxy for LAN use while keeping admin routes private."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch-upstream.py PATH_TO_ANISETTE_PROXY")

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
anchor = "        # ---- 控制端点 ----\n"
guard = (
    "        # AltStore clients on the LAN may use the Anisette API, but the "
    "proxy management API stays loopback-only.\n"
    "        if base.startswith(\"/_\") and self.client_address[0] not in "
    "(\"127.0.0.1\", \"::1\"):\n"
    "            return self._json({\"error\": \"forbidden\"}, 403)\n\n"
)

if guard in source:
    print("Anisette proxy access-control patch already present")
    raise SystemExit(0)

if source.count(anchor) != 1:
    raise SystemExit("Expected upstream Anisette proxy control-route marker exactly once; upstream changed")

path.write_text(source.replace(anchor, guard + anchor, 1), encoding="utf-8")
print("Patched upstream Anisette proxy: LAN API enabled, remote admin routes blocked")
