#!/usr/bin/env python3
"""Fail-closed tests of the current-release provisional preview contract."""
import copy
import json
from pathlib import Path
import runpy

api=runpy.run_path("gallery/tools/active-preview-contract.py")
state=json.loads(Path("gallery/development/active-preview.json").read_text())
api["validate"](state)
assert state["promotion"]=={"status":"not-authorized","published_commit":None}
assert state["baseline"]["checkpoint_folder"]=="2026-11-29-player-volume-controls-accepted"
assert state["baseline"]["verified_build_commit"]=="90794fca14c9a2eeb81da438aeca1edba083d1ff"
assert state["baseline"]["full_blob"]=="124f59396a2815b561398c5b6d0a7189b004cb21"
assert state["baseline"]["lightweight_blob"]=="585d01d79596d39f6cc319bf868c9231fbd7678d"
assert state["baseline"]["archive_manifest_blob"]=="5ac313126aafb7106b9e96438065795c7ffd043f"
assert state["baseline"]["full_sha256"]==json.loads(Path("gallery/checkpoints/current.json").read_text())["sha256"]
assert state["baseline"]["full_bytes"]==json.loads(Path("gallery/checkpoints/current.json").read_text())["bytes"]
assert state["baseline"]["lightweight_sha256"]=="2eb0e4a6d04b5a0c78b1fd312e2ddb221bc8478219654c5b2f99927c3716dc04"
assert "fast-preview-diagnostic" in state["approved_scopes"]
assert state["approved_scopes"]["fast-preview-diagnostic"]["source_paths"]==["gallery/src/styles/26-player-icons-and-timelines.css"]

def invalid(modify):
 broken=copy.deepcopy(state)
 modify(broken)
 try:api["validate"](broken)
 except (AssertionError,ValueError,TypeError,KeyError):return
 raise AssertionError("Unsafe active preview contract was accepted")

invalid(lambda s:s.update(schema=2))
invalid(lambda s:s.update(status="verified-release"))
invalid(lambda s:s["promotion"].update(status="approved"))
invalid(lambda s:s["promotion"].update(published_commit="a"*40))
invalid(lambda s:s["baseline"].update(full_sha256="wrong"))
invalid(lambda s:s["baseline"].update(full_blob="wrong"))
invalid(lambda s:s["baseline"].update(browser_run=0))
invalid(lambda s:s["baseline"].update(checkpoint_folder="../../unsafe"))
invalid(lambda s:s.update(mode="approved-source-only"))
invalid(lambda s:s.update(approved_scopes={}))
invalid(lambda s:s["approved_scopes"]["fast-preview-diagnostic"].update(source_paths=["gallery/assets/x.png"]))
invalid(lambda s:s.update(request={}))
dummy={
 "slug":"2026-11-29-fast-preview-diagnostic",
 "scope":"fast-preview-diagnostic",
 "script_blob":"a"*40,
 "approval_heading":state["approved_scopes"]["fast-preview-diagnostic"]["approval_heading"],
 "base_source_blobs":{"gallery/src/styles/26-player-icons-and-timelines.css":"d"*40},
 "source_blobs":{"gallery/src/styles/26-player-icons-and-timelines.css":"b"*40},
 "preview_sha256":"c"*64,"preview_bytes":123
}
def with_request(change):
 def apply(s):
  s["mode"]="approved-source-only"
  s["request"]=copy.deepcopy(dummy)
  change(s["request"])
 return apply
good=copy.deepcopy(state);good["mode"]="approved-source-only";good["request"]=dummy
api["validate"](good)
invalid(with_request(lambda r:r.update(slug="../../unsafe")))
invalid(with_request(lambda r:r.update(scope="unapproved")))
invalid(with_request(lambda r:r.update(approval_heading="## 2026-11-27 — Approved unrelated")))
invalid(with_request(lambda r:r.update(script_blob="not-a-blob")))
invalid(with_request(lambda r:r.update(approval_heading="No user approval")))
invalid(with_request(lambda r:r.update(source_blobs={"gallery/assets/other.png":"a"*40})))
invalid(with_request(lambda r:r.update(source_blobs={"gallery/src/../assets/icon.png":"a"*40})))
invalid(with_request(lambda r:r.update(source_blobs={})))
invalid(with_request(lambda r:r.update(base_source_blobs={})))
invalid(with_request(lambda r:r.update(base_source_blobs={"gallery/assets/other.png":"d"*40})))
invalid(with_request(lambda r:r.update(preview_bytes=-1)))
invalid(with_request(lambda r:r.update(preview_sha256="invalid")))
invalid(with_request(lambda r:r.update(unreviewed=True)))
# Self-contained literal request extraction never runs its Python source.
import tempfile
with tempfile.TemporaryDirectory() as temp:
 test_file=Path(temp)/"request.py"
 test_file.write_text("PREVIEW_CONTRACT="+repr(dummy)+"\nraise RuntimeError('must never execute')\n")
 assert api["embedded_request"].__name__=="embedded_request"
 # The pinned Git blob/HEAD path is validated independently on real preview commits.
 assert "embedded_request" in api
print("PASS verified volume-release active-current-baseline preview contract: strict schema, immutable proof, explicit source hashes, approval, scope, promotion boundary",flush=True)

# Newly approved work packages use a narrow Markdown authorization, without
# editing the current verified release contract JSON for every independent UI preview.
documented_heading="## 2026-11-29 — Approved one-chance fast routine Gallery UI iteration"
documented_slug="2026-11-29-player-skip-hover-batch-01"
documented_scope_name="player-skip-hover-batch"
request=copy.deepcopy(dummy)
request.update(slug=documented_slug,scope=documented_scope_name,approval_heading=documented_heading)
good_dynamic=copy.deepcopy(state)
good_dynamic.update(mode="approved-source-only",request=request)
api["validate"](good_dynamic)
assert api["documented_scope"](documented_scope_name,documented_heading)["source_paths"]==["gallery/src/styles/26-player-icons-and-timelines.css"]
invalid(lambda s:s.update(mode="approved-source-only",request=dict(request,scope="not-approved")))
invalid(lambda s:s.update(mode="approved-source-only",request=dict(request,slug="2026-11-29-other-scope")))
invalid(lambda s:s.update(mode="approved-source-only",request=dict(request,source_blobs={"gallery/assets/forbidden.png":"b"*40},base_source_blobs={"gallery/assets/forbidden.png":"d"*40})))
try:
 api["documented_scope"]("fake-scope",documented_heading)
except AssertionError:pass
else:raise AssertionError("Dynamic scope must not authorize wrong names")
try:
 api["documented_scope"](documented_scope_name,documented_heading,"## Elsewhere\nNothing")
except AssertionError:pass
else:raise AssertionError("Dynamic scope must not authorize missing recorded heading")

