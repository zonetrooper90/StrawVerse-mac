#!/usr/bin/env python3
"""Approved isolated simultaneous per-chevron fill; released Gallery unchanged."""
PREVIEW_CONTRACT={
 "slug":"2026-11-29-player-skip-directional-fill-02",
 "scope":"player-skip-directional-fill",
 "approval_heading":"## 2026-11-29 — Approved directional transport fill from flat edge to tip preview",
 "base_source_blobs":{
  "gallery/src/js/11b-player-page.js":"46579ad867f0d43c23ef43fa37a0a155092e8ab2",
  "gallery/src/styles/26-player-icons-and-timelines.css":"7c83799f8f4e09f2afb1ea31888d82178935d639"
 },
 "source_blobs":{
  "gallery/src/js/11b-player-page.js":"7510d074f6033e064aaf642712e7e7d6f8e77c6c",
  "gallery/src/styles/26-player-icons-and-timelines.css":"45696c99ab069f454b07ada450a489d377a4a735"
 },
 "preview_sha256":"598527538ee9bdbf41930b20cb2a036c7c4a83ef34ca63c5f71189d72d4cb270",
 "preview_bytes":666058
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
 ("${icon('rewind10',29)}","<svg class=\"icon\" width=\"29\" height=\"29\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.7\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><defs><clipPath id=\"g-skip-rewind-clip-first\" clipPathUnits=\"userSpaceOnUse\"><rect class=\"player-skip-fill-wipe\" x=\"13\" y=\"5\" width=\"8\" height=\"14\"/></clipPath><clipPath id=\"g-skip-rewind-clip-second\" clipPathUnits=\"userSpaceOnUse\"><rect class=\"player-skip-fill-wipe\" x=\"2\" y=\"5\" width=\"8\" height=\"14\"/></clipPath></defs><g class=\"player-skip-fill\"><use href=\"#g-skip-rewind-first\" clip-path=\"url(#g-skip-rewind-clip-first)\"/><use href=\"#g-skip-rewind-second\" clip-path=\"url(#g-skip-rewind-clip-second)\"/></g><path id=\"g-skip-rewind-first\" d=\"M21 5v14l-8 -7l8 -7\"/><path id=\"g-skip-rewind-second\" d=\"M10 5v14l-8 -7l8 -7\"/></svg>"),
 ("<polyline id=\"player-morph-first\" points=\"3,5 3,19 11,12 3,5\"></polyline><polyline id=\"player-morph-second\" points=\"14,5 14,19 22,12 14,5\"></polyline>","<defs><clipPath id=\"g-skip-forward-clip-first\" clipPathUnits=\"userSpaceOnUse\"><rect class=\"player-skip-fill-wipe\" x=\"3\" y=\"5\" width=\"8\" height=\"14\"/></clipPath><clipPath id=\"g-skip-forward-clip-second\" clipPathUnits=\"userSpaceOnUse\"><rect class=\"player-skip-fill-wipe\" x=\"14\" y=\"5\" width=\"8\" height=\"14\"/></clipPath></defs><g class=\"player-skip-fill\"><use href=\"#player-morph-first\" clip-path=\"url(#g-skip-forward-clip-first)\"/><use href=\"#player-morph-second\" clip-path=\"url(#g-skip-forward-clip-second)\"/></g><polyline id=\"player-morph-first\" points=\"3,5 3,19 11,12 3,5\"></polyline><polyline id=\"player-morph-second\" points=\"14,5 14,19 22,12 14,5\"></polyline>")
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
after=before+"\n/* Each transport triangle reveals its own fill simultaneously from flat edge\n   to point. Stroke outlines and forward/Next morph retain original geometry. */\n#rewind10:hover:not(:disabled),\n#rewind10:focus-visible:not(:disabled),\n#forward10:hover:not(:disabled),\n#forward10:focus-visible:not(:disabled),\nbody[data-theme] #rewind10:hover:not(:disabled),\nbody[data-theme] #rewind10:focus-visible:not(:disabled),\nbody[data-theme] #forward10:hover:not(:disabled),\nbody[data-theme] #forward10:focus-visible:not(:disabled){background:transparent}\n#rewind10 .player-skip-fill,\n#forward10 .player-skip-fill{fill:currentColor;stroke:none;pointer-events:none}\n#rewind10 .player-skip-fill-wipe,\n#forward10 .player-skip-fill-wipe{\n transform-box:fill-box;\n transform:scaleX(0);\n transition:transform 300ms cubic-bezier(.22,.7,.25,1);\n}\n#rewind10 .player-skip-fill-wipe{transform-origin:right center}\n#forward10 .player-skip-fill-wipe{transform-origin:left center}\n#rewind10:is(:hover,:focus-visible):not(:disabled) .player-skip-fill-wipe,\n#forward10:is(:hover,:focus-visible):not(:disabled) .player-skip-fill-wipe{transform:scaleX(1)}\n@media(prefers-reduced-motion:reduce){\n #rewind10 .player-skip-fill-wipe,\n #forward10 .player-skip-fill-wipe{transition:none!important}\n}\n".encode("utf-8")
assert blob(after)==PREVIEW_CONTRACT["source_blobs"][str(css)],"Player CSS result blob mismatch"
css.write_bytes(after)
assert css.read_bytes()==after,"Player CSS patch readback mismatch"
