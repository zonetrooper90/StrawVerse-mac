#!/usr/bin/env python3
"""Approved isolated icon-only skip hover preview; no canonical Gallery edits."""
PREVIEW_CONTRACT={
 "slug":"2026-11-29-player-skip-filled-hover-01",
 "scope":"player-skip-filled-hover",
 "approval_heading":"## 2026-11-29 — Approved rewind/forward icon-only filled hover preview",
 "base_source_blobs":{"gallery/src/styles/26-player-icons-and-timelines.css":"7c83799f8f4e09f2afb1ea31888d82178935d639"},
 "source_blobs":{"gallery/src/styles/26-player-icons-and-timelines.css":"6f89152fc4152ae8532175021b6f9765911e5456"},
 "preview_sha256":"cb70530d862542afed75fdffe260efda7d5dd2b35fca9cd9d80210a22dac5aa0",
 "preview_bytes":664449
}
from pathlib import Path
import hashlib

def git_blob(data):
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\\0"+data).hexdigest()

target=Path("gallery/src/styles/26-player-icons-and-timelines.css")
before=target.read_bytes()
assert git_blob(before)==PREVIEW_CONTRACT["base_source_blobs"][str(target)],"Original CSS blob drift"
addition="\n/* Player skip controls: transparent hover surface and filled existing triangles.\n   Keep the icon/button geometry and keyboard-visible focus outline unchanged. */\n#rewind10:hover:not(:disabled),\n#rewind10:focus-visible:not(:disabled),\n#forward10:hover:not(:disabled),\n#forward10:focus-visible:not(:disabled),\nbody[data-theme] #rewind10:hover:not(:disabled),\nbody[data-theme] #rewind10:focus-visible:not(:disabled),\nbody[data-theme] #forward10:hover:not(:disabled),\nbody[data-theme] #forward10:focus-visible:not(:disabled){background:transparent}\n#rewind10 .icon path,\n#forward10 #player-morph-icon polyline{\n fill:transparent;\n transition:fill 180ms ease;\n}\n#rewind10:is(:hover,:focus-visible):not(:disabled) .icon path,\n#forward10:is(:hover,:focus-visible):not(:disabled) #player-morph-icon polyline{fill:currentColor}\n@media(prefers-reduced-motion:reduce){\n #rewind10 .icon path,#forward10 #player-morph-icon polyline{transition:none!important}\n}\n".encode("utf-8")
after=before+addition
assert git_blob(after)==PREVIEW_CONTRACT["source_blobs"][str(target)],"Patched CSS blob drift"
target.write_bytes(after)
assert target.read_bytes()==after,"CSS readback mismatch"
