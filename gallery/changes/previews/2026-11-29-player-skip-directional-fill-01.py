#!/usr/bin/env python3
"""Approved isolated directional Player skip-fill preview; released app unchanged."""
PREVIEW_CONTRACT={
 "slug":"2026-11-29-player-skip-directional-fill-01",
 "scope":"player-skip-directional-fill",
 "approval_heading":"## 2026-11-29 — Approved directional transport fill from flat edge to tip preview",
 "base_source_blobs":{
  "gallery/src/js/11b-player-page.js":"46579ad867f0d43c23ef43fa37a0a155092e8ab2",
  "gallery/src/styles/26-player-icons-and-timelines.css":"7c83799f8f4e09f2afb1ea31888d82178935d639"
 },
 "source_blobs":{
  "gallery/src/js/11b-player-page.js":"d89d0dc1d221cddba186401cba4f79b6ccc0e078",
  "gallery/src/styles/26-player-icons-and-timelines.css":"1d338a5dca82ef8f7cd8e2b214763bab499bc409"
 },
 "preview_sha256":"4182b3ad829d6a5bfa1a631c05123db826af981607c39112df858062ef8935dc",
 "preview_bytes":665627
}
from pathlib import Path
import hashlib

def blob(data):
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

js=Path("gallery/src/js/11b-player-page.js")
before=js.read_bytes()
assert blob(before)==PREVIEW_CONTRACT["base_source_blobs"][str(js)],"Player page source baseline drift"
after=before
for old,new in [
 ("${icon('rewind10',29)}","<svg class=\"icon\" width=\"29\" height=\"29\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.7\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><defs><clipPath id=\"g-skip-rewind-clip\" clipPathUnits=\"userSpaceOnUse\"><rect class=\"player-skip-fill-wipe\" x=\"0\" y=\"0\" width=\"24\" height=\"24\"/></clipPath></defs><g class=\"player-skip-fill\" clip-path=\"url(#g-skip-rewind-clip)\"><use href=\"#g-skip-rewind-first\"/><use href=\"#g-skip-rewind-second\"/></g><path id=\"g-skip-rewind-first\" d=\"M21 5v14l-8 -7l8 -7\"/><path id=\"g-skip-rewind-second\" d=\"M10 5v14l-8 -7l8 -7\"/></svg>"),
 ("<polyline id=\"player-morph-first\" points=\"3,5 3,19 11,12 3,5\"></polyline><polyline id=\"player-morph-second\" points=\"14,5 14,19 22,12 14,5\"></polyline>","<defs><clipPath id=\"g-skip-forward-clip\" clipPathUnits=\"userSpaceOnUse\"><rect class=\"player-skip-fill-wipe\" x=\"0\" y=\"0\" width=\"24\" height=\"24\"/></clipPath></defs><g class=\"player-skip-fill\" clip-path=\"url(#g-skip-forward-clip)\"><use href=\"#player-morph-first\"/><use href=\"#player-morph-second\"/></g><polyline id=\"player-morph-first\" points=\"3,5 3,19 11,12 3,5\"></polyline><polyline id=\"player-morph-second\" points=\"14,5 14,19 22,12 14,5\"></polyline>")
]:
 old,new=old.encode("utf-8"),new.encode("utf-8")
 assert after.count(old)==1,"Exact Player icon anchor drift"
 after=after.replace(old,new,1)
assert blob(after)==PREVIEW_CONTRACT["source_blobs"][str(js)],"Player page result blob mismatch"
js.write_bytes(after)
assert js.read_bytes()==after,"Player page patch readback mismatch"

css=Path("gallery/src/styles/26-player-icons-and-timelines.css")
before=css.read_bytes()
assert blob(before)==PREVIEW_CONTRACT["base_source_blobs"][str(css)],"Player CSS baseline drift"
after=before+"\n/* Directional fills for existing skip-triangle geometry: flat edge to tip.\n   Original strokes stay stationary and in front; morph references stay linked. */\n#rewind10:hover:not(:disabled),\n#rewind10:focus-visible:not(:disabled),\n#forward10:hover:not(:disabled),\n#forward10:focus-visible:not(:disabled),\nbody[data-theme] #rewind10:hover:not(:disabled),\nbody[data-theme] #rewind10:focus-visible:not(:disabled),\nbody[data-theme] #forward10:hover:not(:disabled),\nbody[data-theme] #forward10:focus-visible:not(:disabled){background:transparent}\n#rewind10 .player-skip-fill,\n#forward10 .player-skip-fill{fill:currentColor;stroke:none;pointer-events:none}\n#rewind10 .player-skip-fill-wipe,\n#forward10 .player-skip-fill-wipe{\n transform-box:view-box;\n transform:scaleX(0);\n transition:transform 300ms cubic-bezier(.22,.7,.25,1);\n}\n#rewind10 .player-skip-fill-wipe{transform-origin:100% 50%}\n#forward10 .player-skip-fill-wipe{transform-origin:0% 50%}\n#rewind10:is(:hover,:focus-visible):not(:disabled) .player-skip-fill-wipe,\n#forward10:is(:hover,:focus-visible):not(:disabled) .player-skip-fill-wipe{transform:scaleX(1)}\n@media(prefers-reduced-motion:reduce){\n #rewind10 .player-skip-fill-wipe,\n #forward10 .player-skip-fill-wipe{transition:none!important}\n}\n".encode("utf-8")
assert blob(after)==PREVIEW_CONTRACT["source_blobs"][str(css)],"Player CSS result blob mismatch"
css.write_bytes(after)
assert css.read_bytes()==after,"Player CSS patch readback mismatch"
