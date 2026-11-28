#!/usr/bin/env python3
"""Second scoped Gallery test-only correction: approved optical G1.2 alignment.

Reapply the EXACT previous approved candidate (six identical application source
fragments plus the independently verified history-row optical test correction).
Change ONLY the G1.2 motion regression's glyph-center assertion, retaining all
motion, timing, route, width, themes, reduced motion and interactions.
The publisher's separate one-entry allowlist expansion is preflight-pinned.
No application artwork, source design, generated HTML or checkpoint hand edits.
"""
import ast
import hashlib
from pathlib import Path
import runpy
import subprocess

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

previous=Path("gallery/changes/pending/2026-11-28-player-toolbar-polish-optical-audit-retry.py")
assert blob(previous.read_bytes())=="a53bda548c91b154fcbd318760367948ce633c89","Previous approved candidate script changed"
original_cmp=Path("gallery/audits/2026-11-28-player-toolbar-polish-optical-audit-retry-compare.py")
current_cmp=Path("gallery/audits/2026-11-28-player-toolbar-polish-g12-optical-audit-retry-compare.py")
assert blob(original_cmp.read_bytes())==blob(current_cmp.read_bytes())=="7cafcb1cfeccff0c333df7a211cebcf8910f4617","Unchanged full/lightweight 48-context comparison missing"

# The only approved publisher code change is one additive, literal path in
# ALLOWED. All pre-existing path, SHA, checkpoint and test gates are retained.
original_publisher=subprocess.check_output(["git","show","HEAD^:gallery/tools/publisher-candidate.py"])
assert blob(original_publisher)=="47f44591bc3394ea34b8643f849badba38528417","Publisher helper baseline changed"
old_allow="         \"gallery/tests/test_history_row_maintenance.py\",\n         \"gallery/tests/test_player_settings_regression.py\","
new_allow="         \"gallery/tests/test_history_row_maintenance.py\",\n         \"gallery/tests/test_g12_toolbar_motion.py\",\n         \"gallery/tests/test_player_settings_regression.py\","
# JSON string literals are valid Python string literals, including escapes.
original_text=original_publisher.decode("utf-8")
assert original_text.count(old_allow)==1,"Publisher allowlist anchor unexpected"
approved_publisher=original_text.replace(old_allow,new_allow,1)
actual_publisher=Path("gallery/tools/publisher-candidate.py").read_bytes()
assert approved_publisher.encode("utf-8")==actual_publisher
assert blob(actual_publisher)=="eb9ba83a58dbe78edd07cd180ecfd2438e1b637d","Unexpected publisher helper edit"

g12=Path("gallery/tests/test_g12_toolbar_motion.py")
assert blob(g12.read_bytes())=="fd3810d2c494062ac99f49c69b52ad3b33e03aab","Original G1.2 audit changed"
old_geometry=r"""    for b,i,size in zip(bs,obj["icons"],(21,21,23)):
        assert near(i["w"],size) and near(i["h"],size),(where,i)
        assert near(b["cx"],i["cx"]) and near(b["cy"],i["cy"]),(where,b,i)"""
new_geometry=r"""    # Exact approved optical offsets (Search, Watch History, Settings).
    # All button-frame, motion, Search interruption and route checks remain.
    offsets=((-0.85,-0.85),(0.75,0.20),(0.0,0.0))
    assert len(bs)==len(obj["icons"])==len(offsets)==3,(where,obj)
    for b,i,size,(dx,dy) in zip(bs,obj["icons"],(21,21,23),offsets):
        assert near(i["w"],size) and near(i["h"],size),(where,i)
        assert near(i["cx"]-b["cx"],dx,.20) and near(i["cy"]-b["cy"],dy,.20),(where,b,i,dx,dy)"""
before=g12.read_text(encoding="utf-8")
assert before.count(old_geometry)==1,"Original G1.2 geometry assertion missing or duplicated"
corrected=before.replace(old_geometry,new_geometry,1)
assert blob(corrected.encode("utf-8"))=="bc7bedf79d52ab2d6a6cdf112bbf980556c78f11","G1.2 correction unexpected byte change"
# Explicitly guarantee 24 Search theme/width contexts per HTML mode, both
# motion preferences, history/settings interrupt tests and exact size/gaps.
for anchor in ('THEMES=("ocean","twilight","ember","slate","glacier","verdant")',
               'WIDTHS=((1100,850),(390,780))',
               'for preference in ("no-preference","reduce"):',
               'search_cycle(page,normal,where)',
               'history_cycle(page,normal,where)',
               'settings_cycle(page,normal,where)',
               'assert near(bs[1]["x"]-bs[0]["right"],8)'):
    assert corrected.count(anchor)==before.count(anchor)>0,("G1.2 coverage drift",anchor)
ast.parse(corrected,filename=str(g12))

# Previous script retains EVERY source blob and the strict, runtime-copy
# history 504 geometry/48 Search assertions already verified by candidate CI.
runpy.run_path(str(previous),run_name="__main__")
g12.write_text(corrected,encoding="utf-8")
assert blob(g12.read_bytes())=="bc7bedf79d52ab2d6a6cdf112bbf980556c78f11"
print("PASS: user-approved source byte-identical; exact G1.2 0.20px optical offsets; all original motion/route/search checks and publisher protections retained",flush=True)
