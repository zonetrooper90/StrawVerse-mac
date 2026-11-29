#!/usr/bin/env python3
"""One reversible and approved G1.2 Player skip-hover batch, preview only."""
PREVIEW_CONTRACT={
  "slug": "2026-11-29-player-skip-hover-batch-01",
  "scope": "player-skip-hover-batch",
  "approval_heading": "## 2026-11-29 — Approved one-chance fast routine Gallery UI iteration",
  "base_source_blobs": {
    "gallery/src/styles/26-player-icons-and-timelines.css": "b5d3e396b46d570445de29f3b986303f6278faa0"
  },
  "source_blobs": {
    "gallery/src/styles/26-player-icons-and-timelines.css": "6629676b3fb2675d86a5942872b98cfa0d8e3ddb"
  },
  "preview_sha256": "c0e5e521ed6849aa24a680b7be0c6900b1980f5780dc20a04e7cf63b3a48d561",
  "preview_bytes": 661300
}
import hashlib
from pathlib import Path
source=Path("gallery/src/styles/26-player-icons-and-timelines.css")
before=source.read_bytes()
blob=lambda raw:hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
assert blob(before)==PREVIEW_CONTRACT["base_source_blobs"][str(source)],"Unexpected Gallery source version"
patch="\n/* Reversible development preview: Player skip-pair hover motion, no frame movement. */\n#rewind10>.icon path,#forward10>.icon path{transition:transform 240ms cubic-bezier(.22,.72,.2,1)}\n#rewind10:is(:hover,:focus-visible)>.icon path:first-child{transform:translateX(1.25px)}\n#rewind10:is(:hover,:focus-visible)>.icon path:last-child{transform:translateX(-1.25px)}\n#forward10:is(:hover,:focus-visible)>.icon path:first-child{transform:translateX(-1.25px)}\n#forward10:is(:hover,:focus-visible)>.icon path:last-child{transform:translateX(1.25px)}\n@media(prefers-reduced-motion:reduce){\n #rewind10>.icon path,#forward10>.icon path{transform:none!important;transition:none!important}\n}\n".encode("utf-8")
assert before.endswith(b"\n") and patch not in before,"Unclean or duplicate source patch"
after=before+patch
assert blob(after)==PREVIEW_CONTRACT["source_blobs"][str(source)],"Unapproved source output"
source.write_bytes(after)
assert source.read_bytes()==after,"Source patch readback failed"
print("PASS reversible Player rewind/forward hover batch: original button geometry and release untouched",flush=True)
