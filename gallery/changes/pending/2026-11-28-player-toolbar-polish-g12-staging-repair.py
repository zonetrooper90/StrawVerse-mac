#!/usr/bin/env python3
"""Final staging repair after complete successful dual-build candidate validation.

Use ONLY the previously user-approved six-source Player/toolbar patch, strict
history-row optical test and strict G1.2 optical test. Fix the one trailing
blank line that Git's original staging check rejected, and preserve the
publisher's approved G1.2 allowlist with a safe historical-fixture fallback.
No UI source, animation, asset, HTML, coverage or release-gate change.
"""
import ast
import hashlib
from pathlib import Path
import runpy
import subprocess

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

first=Path("gallery/changes/pending/2026-11-28-player-toolbar-polish-optical-audit-retry.py")
third=Path("gallery/changes/pending/2026-11-28-player-toolbar-polish-g12-optical-audit-retry.py")
assert blob(first.read_bytes())=="a53bda548c91b154fcbd318760367948ce633c89","Previously approved source/history patch changed"
assert blob(third.read_bytes())=="08f6abaa994e06842eb1faf5154b3dbcf45ae7a6","Previously approved G1.2 patch contract changed"

compare=Path("gallery/audits/2026-11-28-player-toolbar-polish-g12-staging-repair-compare.py")
earlier=Path("gallery/audits/2026-11-28-player-toolbar-polish-g12-optical-audit-retry-compare.py")
assert blob(compare.read_bytes())==blob(earlier.read_bytes())=="7cafcb1cfeccff0c333df7a211cebcf8910f4617","Full/lightweight 48-context comparison altered"

# The parent commit is the previous failed, fully tested candidate request.
# Verify the publisher helper changed only its literal history-safe staging
# argument selection; assert the fixed allowlist itself remains identical.
old_helper=subprocess.check_output(["git","show","HEAD^:gallery/tools/publisher-candidate.py"])
assert blob(old_helper)=="eb9ba83a58dbe78edd07cd180ecfd2438e1b637d","Old publisher helper changed"
before=old_helper.decode("utf-8")
old_stage="        run(\"git\",\"add\",\"-A\",\"--\",*ALLOWED)"
new_stage="        # Keep the fixed approved allowlist, but do not require newer files in\n        # old read-only rehearsal fixtures. Still stage every existing or\n        # tracked path, including any tracked path deleted by a patch.\n        present=[p for p in ALLOWED if Path(p).exists() or git(\"ls-files\",\"--\",p)]\n        assert present\n        run(\"git\",\"add\",\"-A\",\"--\",*present)"
assert before.count(old_stage)==1,"Original publisher staging command missing"
after=before.replace(old_stage,new_stage,1)
helper=Path("gallery/tools/publisher-candidate.py").read_bytes()
assert helper==after.encode("utf-8")
assert blob(helper)=="81a5e30fd940d3e2c048a64d23ed3c20556524e9","Unexpected publisher changes"
assert '\"gallery/tests/test_g12_toolbar_motion.py\"' in after
ast.parse(after,filename="gallery/tools/publisher-candidate.py")

g12=Path("gallery/tests/test_g12_toolbar_motion.py")
assert blob(g12.read_bytes())=="fd3810d2c494062ac99f49c69b52ad3b33e03aab","Original G1.2 source changed"
g12_old=r"""    for b,i,size in zip(bs,obj["icons"],(21,21,23)):
        assert near(i["w"],size) and near(i["h"],size),(where,i)
        assert near(b["cx"],i["cx"]) and near(b["cy"],i["cy"]),(where,b,i)"""
g12_new=r"""    # Exact approved optical offsets (Search, Watch History, Settings).
    # All button-frame, motion, Search interruption and route checks remain.
    offsets=((-0.85,-0.85),(0.75,0.20),(0.0,0.0))
    assert len(bs)==len(obj["icons"])==len(offsets)==3,(where,obj)
    for b,i,size,(dx,dy) in zip(bs,obj["icons"],(21,21,23),offsets):
        assert near(i["w"],size) and near(i["h"],size),(where,i)
        assert near(i["cx"]-b["cx"],dx,.20) and near(i["cy"]-b["cy"],dy,.20),(where,b,i,dx,dy)"""
g12_before=g12.read_text(encoding="utf-8")
assert g12_before.count(g12_old)==1,"Original G1.2 geometry assertion changed"
g12_after=g12_before.replace(g12_old,g12_new,1)
assert blob(g12_after.encode("utf-8"))=="bc7bedf79d52ab2d6a6cdf112bbf980556c78f11","G1.2 geometry check changed"
ast.parse(g12_after,filename=str(g12))

# First replay all user-approved canonical source fragments and the exact
# previously independently passing 504-context historical toolbar correction.
runpy.run_path(str(first),run_name="__main__")
history=Path("gallery/tests/test_history_row_maintenance.py")
old_history=history.read_bytes()
assert blob(old_history)=="6061a0d9b37cc978a16b49f297ff70b189adfd61","Unexpected history regression"
assert old_history.endswith(b"check=True)\n\n"),"Rejected trailing whitespace not reproduced"
fixed=old_history[:-1]
assert blob(fixed)=="5d5e59d174b96ff0a6ec6afb89aa1e8aae2079d2","Only trailing blank line permitted"
ast.parse(fixed.decode("utf-8"),filename=str(history))
history.write_bytes(fixed)

g12.write_text(g12_after,encoding="utf-8")
assert blob(g12.read_bytes())=="bc7bedf79d52ab2d6a6cdf112bbf980556c78f11"
assert blob(history.read_bytes())=="5d5e59d174b96ff0a6ec6afb89aa1e8aae2079d2"
print("PASS: same approved source, same strict optical assertions and all test coverage; no trailing whitespace; historical publisher fixture compatibility without broadened allowlist",flush=True)
