#!/usr/bin/env python3
"""Exact-scope G1.2 reversible Player transport hover correction; provisional only.

The Forward SVG uses morphed polyline children, not shared-icon path children.
The first diagnostic preview omitted this fact. This second immutable request
corrects BOTH buttons and guards Next episode morph behavior.
"""
PREVIEW_CONTRACT={
  "slug": "2026-11-29-player-skip-hover-batch-02",
  "scope": "player-skip-hover-batch",
  "approval_heading": "## 2026-11-29 — Approved one-chance fast routine Gallery UI iteration",
  "base_source_blobs": {
    "gallery/src/styles/26-player-icons-and-timelines.css": "b5d3e396b46d570445de29f3b986303f6278faa0"
  },
  "source_blobs": {
    "gallery/src/styles/26-player-icons-and-timelines.css": "d36c53bc091dfa75e3dc25fda8e9f4f55b54d9b9"
  },
  "preview_sha256": "7d0077af19333d2ea5f05273fa524794ad36025a8e3cdde695760bede84ffa77",
  "preview_bytes": 661382
}
import hashlib
from pathlib import Path
src=Path("gallery/src/styles/26-player-icons-and-timelines.css")
before=src.read_bytes()
blob=lambda raw:hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
assert blob(before)==PREVIEW_CONTRACT["base_source_blobs"][str(src)],"Unexpected canonical CSS"
html=Path("gallery/src/js/11b-player-page.js").read_text(encoding="utf-8")
motion=Path("gallery/src/js/11f-player-motion.js").read_text(encoding="utf-8")
assert html.count('<polyline id="player-morph-first"')==1 and html.count('<polyline id="player-morph-second"')==1,"Forward must retain two polyline chevrons"
assert "target?'Next episode':'Forward 10 seconds'" in motion,"Do not animate Next episode mode"
patch="\n/* Reversible development preview: Player skip-pair hover motion, no frame movement. */\n#rewind10>.icon path,#forward10>.icon polyline{transition:transform 240ms cubic-bezier(.22,.72,.2,1)}\n#rewind10:is(:hover,:focus-visible)>.icon path:first-child{transform:translateX(1.25px)}\n#rewind10:is(:hover,:focus-visible)>.icon path:last-child{transform:translateX(-1.25px)}\n#forward10[aria-label=\"Forward 10 seconds\"]:is(:hover,:focus-visible)>.icon polyline:first-child{transform:translateX(-1.25px)}\n#forward10[aria-label=\"Forward 10 seconds\"]:is(:hover,:focus-visible)>.icon polyline:last-child{transform:translateX(1.25px)}\n@media(prefers-reduced-motion:reduce){\n #rewind10>.icon path,#forward10>.icon polyline{transform:none!important;transition:none!important}\n}\n".encode("utf-8")
assert before.endswith(b"\n") and patch not in before,"Unclean or duplicate source patch"
after=before+patch
assert blob(after)==PREVIEW_CONTRACT["source_blobs"][str(src)],"Unapproved source output"
src.write_bytes(after)
assert src.read_bytes()==after,"Source patch readback failed"
print("PASS corrected Player rewind paths + forward polylines, Next episode exempt, reduced-motion static, release untouched",flush=True)
