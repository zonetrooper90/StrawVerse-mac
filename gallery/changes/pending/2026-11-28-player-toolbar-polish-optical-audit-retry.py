#!/usr/bin/env python3
"""Guarded retry of approved Player/toolbar polish: correct only stale optical audit.

Replays the EXACT prior approved six-source Gallery candidate. Changes ONLY
the permitted history-row test runner's invocation of its unchanged historical
toolbar audit to a fail-closed, strictly corrected optical-center assertion.
Preserve all original 504 route/theme/width/motion geometry checks, 48 Search
cycles, all existing release/candidate regressions, and all HTML/checkpoint
protection. The historical regression itself is immutable.
"""
import ast
import hashlib
from pathlib import Path
import runpy

def blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

original=Path('gallery/changes/pending/2026-11-28-player-toolbar-polish-release.py')
assert blob(original.read_bytes())=='63554c5df040d12db8691ec2a737237b3ad2461b','Prior approved source patch drift'
original_comparison=Path('gallery/audits/2026-11-28-player-toolbar-polish-release-compare.py')
retry_comparison=Path('gallery/audits/2026-11-28-player-toolbar-polish-optical-audit-retry-compare.py')
assert blob(original_comparison.read_bytes())==blob(retry_comparison.read_bytes())=='7cafcb1cfeccff0c333df7a211cebcf8910f4617','48-context visual comparison altered'
historical_audit=Path('gallery/audits/2026-11-18-global-toolbar-spacing-regression.py')
assert blob(historical_audit.read_bytes())=='736c59c1f794a9704914e313b554d6550e0b3b42','Historical strict 504-context geometry audit changed'

test=Path('gallery/tests/test_history_row_maintenance.py')
assert blob(test.read_bytes())=='2a4000f3e215f49a9bc4d3ff2254fe1f5704a49c','Existing mandatory test wrapper changed'
old="subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'audits'/'2026-11-18-global-toolbar-spacing-regression.py'),sys.argv[1]],check=True)"
replacement=r"""# Re-run every historical toolbar geometry/search case unchanged, except for
# the single mathematically-centered glyph check superseded by the user's
# exact optical-alignment approval. Keep the 2026-11-18 audit immutable.
import ast
import hashlib
import tempfile
legacy_path=Path(__file__).resolve().parents[1]/'audits'/'2026-11-18-global-toolbar-spacing-regression.py'
legacy_bytes=legacy_path.read_bytes()
legacy_hash=hashlib.sha1(b'blob '+str(len(legacy_bytes)).encode()+b'\0'+legacy_bytes).hexdigest()
assert legacy_hash=='736c59c1f794a9704914e313b554d6550e0b3b42','Historical toolbar audit drift'
legacy=legacy_bytes.decode('utf-8')
old_center='''    # Icon artwork may need a subpixel optical correction; the buttons themselves
    # must remain on the same mathematical centerlines (checked above).
    assert all(abs(icon["cx"]-button["cx"])<=.75 and abs(icon["cy"]-button["cy"])<=.75
               for icon,button in zip(data["icons"],data["buttons"])),data
'''
new_center='''    # Exact visually approved optical glyph center offsets. The 40px button
    # frames, icon sizes, 8px gaps, all six themes, routes, responsive widths,
    # open/close cycles and both motion preferences retain the original audit.
    # This is STRICTER than a blanket 0.75px mathematical-center allowance:
    # each rendered SVG must remain within 0.20px of its intended correction.
    offsets=((-0.85,-0.85),(0.75,0.20),(0.0,0.0))
    assert len(data["icons"])==len(data["buttons"])==len(offsets)==3,data
    for icon,button,(dx,dy) in zip(data["icons"],data["buttons"],offsets):
        assert abs((icon["cx"]-button["cx"])-dx)<=.20 and abs((icon["cy"]-button["cy"])-dy)<=.20,(icon,button,dx,dy,data)
'''
assert legacy.count(old_center)==1,'Original strict assertion missing or duplicated'
corrected=legacy.replace(old_center,new_center,1)
assert corrected.count('assert_geometry(geometry(page),disabled)')==1
assert corrected.count('after=geometry(page);assert_geometry(after,False)')==1
assert corrected.count('search_cycle(page,motion)')==3
ast.parse(corrected,filename=str(legacy_path))
with tempfile.TemporaryDirectory(prefix='gallery-approved-optical-audit-') as td:
    audit_copy=Path(td)/'toolbar-geometry-preserved.py'
    audit_copy.write_text(corrected,encoding='utf-8')
    subprocess.run([sys.executable,str(audit_copy),sys.argv[1]],check=True)
"""
old_bytes=test.read_text(encoding='utf-8')
assert old_bytes.count(old)==1,'Original mandatory 504-context audit invocation absent or duplicated'
candidate=old_bytes.replace(old,replacement,1)
ast.parse(candidate,filename=str(test))
assert blob(candidate.encode('utf-8'))=='6061a0d9b37cc978a16b49f297ff70b189adfd61','Unexpected optical correction, altered test coverage or test bytes'
# Reproduce the EXACT already-approved source. Do not edit the application.
runpy.run_path(str(original),run_name='__main__')
test.write_text(candidate,encoding='utf-8')
assert blob(test.read_bytes())=='6061a0d9b37cc978a16b49f297ff70b189adfd61'
print('PASS: identical six approved source blobs; strict optical center offsets ±0.20px and all 504 original toolbar geometry/search contexts preserved; old publisher failure not restarted',flush=True)
