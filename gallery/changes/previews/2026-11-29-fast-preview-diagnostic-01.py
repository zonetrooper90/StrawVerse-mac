#!/usr/bin/env python3
"""Disposable G1.2 development-preview-only visual diagnostic.

Never publish this marker, change approved application source, or stage a release.
Runs only inside the exact-commit detached preview worktree.
"""
PREVIEW_CONTRACT={
    "slug": "2026-11-29-fast-preview-diagnostic-01",
    "scope": "fast-preview-diagnostic",
    "approval_heading": "## 2026-11-29 — Approved durable current-release fast-preview handoff and disposable diagnostic exercise",
    "base_source_blobs": {
        "gallery/src/styles/26-player-icons-and-timelines.css": "b5d3e396b46d570445de29f3b986303f6278faa0"
    },
    "source_blobs": {
        "gallery/src/styles/26-player-icons-and-timelines.css": "0c9ee97ab02211d5129f7e1c305ea31f2980f1f5"
    },
    "preview_sha256": "ef29f36aa76b91ba35f9c61b1905cb184f2c3b956d7047bb25687e33a7e9b75e",
    "preview_bytes": 661021
}
import hashlib
from pathlib import Path

source=Path("gallery/src/styles/26-player-icons-and-timelines.css")
original=source.read_bytes()
git_blob=lambda data: hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
assert git_blob(original)==PREVIEW_CONTRACT["base_source_blobs"][source.as_posix()], "Unexpected Gallery source version"
marker=(
    b'\n/* Disposable Gallery fast-preview proof only; never publish this marker. */\n'
    b'body[data-theme]::after{content:"DEVELOPMENT PREVIEW - TEST ONLY";position:fixed;top:7px;right:7px;z-index:2147483647;padding:5px 8px;border:1px solid #ffc783;border-radius:6px;background:#31271f;color:#fff4db;font:700 11px/1.2 system-ui,sans-serif;pointer-events:none;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,.4)}\n'
)
assert marker not in original and original.endswith(b"\n"), "Unsafe or duplicate diagnostic insertion"
changed=original+marker
assert git_blob(changed)==PREVIEW_CONTRACT["source_blobs"][source.as_posix()], "Diagnostic CSS drift"
source.write_bytes(changed)
assert source.read_bytes()==changed, "Diagnostic source read-back failed"
print("PASS disposable visible fast-preview marker: only isolated CSS source changed",flush=True)
