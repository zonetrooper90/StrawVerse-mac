#!/usr/bin/env python3
"""Approved isolated icon-only skip hover preview; no canonical Gallery edits."""
PREVIEW_CONTRACT={
 "slug":"2026-11-29-player-skip-filled-hover-03",
 "scope":"player-skip-filled-hover",
 "approval_heading":"## 2026-11-29 — Approved rewind/forward icon-only filled hover preview",
 "base_source_blobs":{"gallery/src/styles/26-player-icons-and-timelines.css":"7c83799f8f4e09f2afb1ea31888d82178935d639"},
 "source_blobs":{"gallery/src/styles/26-player-icons-and-timelines.css":"d8c788e13fdcc59ae56917769423aabd597ce4aa"},
 "preview_sha256":"0e60806dbeecbe512d8ffa12a11a6e92c9761f516254cf940d6cf655aae02925",
 "preview_bytes":664480
}
from pathlib import Path
import hashlib

def git_blob(data):
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

target=Path("gallery/src/styles/26-player-icons-and-timelines.css")
before=target.read_bytes()
assert git_blob(before)==PREVIEW_CONTRACT["base_source_blobs"][str(target)],"Original CSS blob drift"
addition="\n/* Player skip controls: existing triangles acquire opacity smoothly.\n   Neither button frame nor icon geometry moves; keyboard focus stays visible. */\n#rewind10:hover:not(:disabled),\n#rewind10:focus-visible:not(:disabled),\n#forward10:hover:not(:disabled),\n#forward10:focus-visible:not(:disabled),\nbody[data-theme] #rewind10:hover:not(:disabled),\nbody[data-theme] #rewind10:focus-visible:not(:disabled),\nbody[data-theme] #forward10:hover:not(:disabled),\nbody[data-theme] #forward10:focus-visible:not(:disabled){background:transparent}\n#rewind10 .icon path,\n#forward10 #player-morph-icon polyline{\n fill:currentColor;\n fill-opacity:0;\n transition:fill-opacity 260ms cubic-bezier(.2,.7,.2,1);\n}\n#rewind10:is(:hover,:focus-visible):not(:disabled) .icon path,\n#forward10:is(:hover,:focus-visible):not(:disabled) #player-morph-icon polyline{fill-opacity:1}\n@media(prefers-reduced-motion:reduce){\n #rewind10 .icon path,#forward10 #player-morph-icon polyline{transition:none!important}\n}\n".encode("utf-8")
after=before+addition
assert git_blob(after)==PREVIEW_CONTRACT["source_blobs"][str(target)],"Patched CSS blob drift"
target.write_bytes(after)
assert target.read_bytes()==after,"CSS readback mismatch"
