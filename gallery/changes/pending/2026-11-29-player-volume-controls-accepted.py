#!/usr/bin/env python3
"""Publish ONLY the user-accepted Player volume refinement through Gallery's guarded publisher.

The exact approved temporary preview patch is replayed once into canonical source.
The controlled candidate workflow builds both HTML versions, runs all original
required checks, and stages a *new* immutable checkpoint only after passing.
"""
import hashlib
from pathlib import Path
import runpy

PREVIEW=Path("gallery/changes/previews/2026-11-29-player-volume-inline-feedback-04.py")
EXPECTED_PREVIEW_BLOB="ad1e90197f761522bc541b6f905bd1511a01e0c7"
EXPECTED_SOURCE={
    "gallery/src/js/11g-player-playback.js":"f618e7181e06ca5433f1cbc2a76a27121d325143",
    "gallery/src/js/11h-player-controls.js":"0fb9048b6c518be8ca695864c1b334a461991aed",
    "gallery/src/styles/26-player-icons-and-timelines.css":"7c83799f8f4e09f2afb1ea31888d82178935d639",
}
EXPECTED_LIGHT_SHA256="2eb0e4a6d04b5a0c78b1fd312e2ddb221bc8478219654c5b2f99927c3716dc04"
EXPECTED_LIGHT_BYTES=663498

def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

assert git_blob(PREVIEW.read_bytes())==EXPECTED_PREVIEW_BLOB, "Accepted preview script drift"
record=runpy.run_path(str(PREVIEW),run_name="__main__")
assert record["PREVIEW_CONTRACT"]["preview_sha256"]==EXPECTED_LIGHT_SHA256
assert record["PREVIEW_CONTRACT"]["preview_bytes"]==EXPECTED_LIGHT_BYTES
assert record["PREVIEW_CONTRACT"]["source_blobs"]==EXPECTED_SOURCE
for path,expected_blob in EXPECTED_SOURCE.items():
    assert git_blob(Path(path).read_bytes())==expected_blob, f"Approved source mismatch: {path}"

builder=runpy.run_path("gallery/tools/build-gallery.py")
light=builder["build"]("development")
assert len(light)==EXPECTED_LIGHT_BYTES and hashlib.sha256(light).hexdigest()==EXPECTED_LIGHT_SHA256, "Accepted lightweight output drift"
assert b"Reversible development preview: Player skip-pair hover motion" not in light, "Rejected rewind/forward hover motion included"
print("PASS: exact visually approved Player volume source only; both release HTML versions will be built and checked by guarded publisher",flush=True)
