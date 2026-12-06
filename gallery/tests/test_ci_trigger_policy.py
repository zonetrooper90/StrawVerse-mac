#!/usr/bin/env python3
"""Fail-closed synthetic GitHub push-path regression for Gallery.

Markdown-only and fingerprint-verified isolated A2 Mac-only pushes can omit
retesting unchanged Gallery browser inputs. Shared source and releases still
require the complete original suite. Integrity CI checks this trigger policy.
It does NOT modify or mock actual CI, release checks, or an HTML deliverable.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
BROWSER = (ROOT / ".github/workflows/gallery-transition-ui.yml").read_text()
INTEGRITY = (ROOT / ".github/workflows/gallery-checkpoint-integrity.yml").read_text()
PUBLISHER = (ROOT / ".github/workflows/gallery-controlled-publish.yml").read_text()

def push_paths(workflow):
    text = workflow.split("\n  push:\n", 1)[1].split("\n  workflow_dispatch:", 1)[0]
    rows = text.split("\n")
    start = rows.index("    paths:") + 1
    patterns = []
    for line in rows[start:]:
        if line.startswith("      #") or not line.strip():
            continue
        if not line.startswith("      - '") or not line.endswith("'"):
            break
        patterns.append(line[len("      - '"):-1])
    assert patterns and any(not p.startswith("!") for p in patterns)
    return patterns

def glob_matches(pattern, filename):
    # GitHub path-glob subset in these two workflow files. **/ matches
    # zero or more directories; * does not cross a path separator.
    out = ["^"]
    i = 0
    while i < len(pattern):
        if pattern[i:i+3] == "**/":
            out.append("(?:[^/]+/)*")
            i += 3
        elif pattern[i:i+2] == "**":
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    out.append("$")
    return re.fullmatch("".join(out), filename) is not None

def matched(patterns, filename):
    included = False
    for pat in patterns:
        negative = pat.startswith("!")
        if glob_matches(pat[1:] if negative else pat, filename):
            included = not negative
    return included

def triggers(patterns, changed):
    return any(matched(patterns, filename) for filename in changed)

bp, ip = push_paths(BROWSER), push_paths(INTEGRITY)
assert "  workflow_dispatch:" in BROWSER and "  workflow_dispatch:" in INTEGRITY
assert "gallery/**" in bp and "gallery/**" in ip
assert "!gallery/*.md" in bp and "!gallery/**/*.md" in bp
assert "!gallery/standalone-mac/**" in bp and "!gallery/mac-local-test/**" in bp
assert "!gallery/changes/previews/**" in bp and "!gallery/changes/previews/**" in ip
assert ".github/workflows/gallery-transition-ui.yml" in bp
assert ".github/workflows/gallery-checkpoint-integrity.yml" in ip
assert "gallery/changes/pending/*.py" in PUBLISHER
assert "gh workflow run gallery-checkpoint-integrity.yml" in PUBLISHER
assert "gh workflow run gallery-transition-ui.yml" in PUBLISHER

docs = (
    "gallery/CHATGPT-INSTRUCTIONS.md", "gallery/WORKFLOW.md",
    "gallery/PROJECT-CONTINUITY.md", "gallery/DEVELOPMENT-STATE.md",
    "gallery/APPROVED-DECISIONS.md", "gallery/integration/README.md",
    "gallery/notes/nested/documentation.md",
)
for doc in docs:
    assert not triggers(bp, [doc]), ("Documentation launched browser regression", doc)
    assert triggers(ip, [doc]), ("Documentation skipped independent integrity", doc)
assert not triggers(bp, list(docs))
assert triggers(ip, list(docs))

# Mac-only development must NOT allocate the expensive unchanged browser
# matrix. It still runs independent checkpoint-integrity and both real native
# verification workflows, with a cryptographic browser-input match on Git.
a2_native = (
    "gallery/standalone-mac/live-status.css",
    "gallery/standalone-mac/build-ui.py",
    "gallery/standalone-mac/smoke-main.cjs",
    "gallery/standalone-mac/browser-proof.py",
    "gallery/standalone-mac/test_browser_proof.py",
    "gallery/mac-local-test/main.cjs",
    "gallery/mac-local-test/test_stage.py",
)
for path in a2_native:
    assert not triggers(bp, [path]), ("Mac-only change launched full browser", path)
    assert triggers(ip, [path]), ("Mac-only change skipped integrity", path)
    assert not triggers(bp, [docs[0], path])
assert not triggers(bp, list(a2_native))
assert triggers(ip, list(a2_native))

application = (
    "gallery/src/styles/26-player-icons-and-timelines.css",
    "gallery/src/js/11g-player-playback.js",
    "gallery/src/Gallery.template.html",
    "gallery/Gallery-current.html", "gallery/Gallery-development.html",
    "gallery/src/build-manifest.json", "gallery/assets/subtitle-preview/shrine-day.png",
    "gallery/tests/test_player_settings_regression.py",
    "gallery/changes/pending/2026-11-29-approved-release.py",
    "gallery/checkpoints/current.json",
    "gallery/development/active-preview.json",
    "gallery/tools/build-gallery.py",
)
for path in application:
    assert triggers(bp, [path]), ("App/release change missed browser CI", path)
    assert triggers(ip, [path]), ("App/release change missed integrity", path)
    assert triggers(bp, [docs[0], path]), ("Mixed doc/app skipped browser", path)
    assert triggers(ip, [docs[0], path]), ("Mixed doc/app skipped integrity", path)
    assert triggers(bp, [a2_native[0], path]), ("Mixed Mac/app skipped browser", path)
    assert triggers(ip, [a2_native[0], path]), ("Mixed Mac/app skipped integrity", path)

# Preview-only iterations retain the established, separately approved fast route.
preview = "gallery/changes/previews/2026-11-29-fast-preview-diagnostic-01.py"
assert not triggers(bp, [preview]) and not triggers(ip, [preview])
assert triggers(bp, [docs[0], application[0]])  # no docs exclusion after source inclusion
assert triggers(bp, [".github/workflows/gallery-transition-ui.yml"])
assert triggers(ip, [".github/workflows/gallery-checkpoint-integrity.yml"])

# All mandatory browser suites, modes, and original exact-build checks remain.
for value in (
    "group: full", "group: lightweight", "suite: subtitle-preview-modes",
    "python3 gallery/tools/restore-checkpoint.py --verify-only",
    "python3 gallery/tools/build-gallery.py --check",
    "python3 gallery/tests/test_transitions.py",
    "python3 gallery/tests/test_coordinated_fades.py",
    "python3 gallery/tests/test_history_row_maintenance.py",
    "python3 gallery/tests/test_player_settings_regression.py",
    "python3 gallery/tests/test_asset_build_modes.py",
):
    assert value in BROWSER, ("Required browser gate missing", value)
assert "continue-on-error:" not in BROWSER
assert "python3 gallery/tools/restore-checkpoint.py --verify-only" in INTEGRITY
assert "python3 gallery/tests/test_checkpoint_roundtrip.py" in INTEGRITY
assert "python3 gallery/tests/test_source_assembly.py" in INTEGRITY
assert "python3 -B gallery/tests/test_publisher_comparison_plan.py" in INTEGRITY
assert "python3 -B gallery/tests/test_ci_trigger_policy.py" in INTEGRITY

# Negative mutation cases prevent broad source bypasses and rule-order regressions.
for bad in (
    [p for p in bp if p != "gallery/**"],
    bp + ["!gallery/**"],
    bp + ["gallery/DEVELOPMENT-STATE.md"],
):
    if bad == bp + ["gallery/DEVELOPMENT-STATE.md"]:
        assert triggers(bad, [docs[3]]), "Unintended reinclude not detected"
    else:
        assert not all(triggers(bad, [p]) for p in application), "Unsafe override accepted"
assert triggers(bp, [application[0]])
print("PASS Gallery push path policy: docs-only fast, mixed/source/release full, preview-only isolated; publisher and original gate coverage intact")

# Guard exact nine unchanged scripts/modes in the REQUIRED browser matrix.
# A job-level failure propagates through the required all-success aggregator.
expected_matrix = {
    ("full", "transitions", "gallery/Gallery-current.html"),
    ("full", "coordinated-fades", "gallery/Gallery-current.html"),
    ("full", "history-row-maintenance", "gallery/Gallery-current.html"),
    ("full", "player-settings-regression", "gallery/Gallery-current.html"),
    ("lightweight", "transitions", "gallery/Gallery-development.html"),
    ("lightweight", "coordinated-fades", "gallery/Gallery-development.html"),
    ("lightweight", "history-row-maintenance", "gallery/Gallery-development.html"),
    ("lightweight", "player-settings-regression", "gallery/Gallery-development.html"),
    ("both", "subtitle-preview-modes", "''"),
}
observed_matrix = re.findall(
    r"^          - group: ([a-z-]+)\n            suite: ([a-z-]+)\n            html: (\S+)$",
    BROWSER, re.MULTILINE,
)
assert len(observed_matrix) == len(set(observed_matrix)) == 9
assert set(observed_matrix) == expected_matrix, ("Incomplete mandatory matrix", observed_matrix)
assert BROWSER.count("    name: browser-routes (") == 1
assert "    if: ${{ always() }}" in BROWSER and "needs: [browser-routes]" in BROWSER
assert 'test "$MATRIX_RESULT" = success' in BROWSER
assert "      fail-fast: false" in BROWSER
assert "      - name: Verify checkpoint and canonical working file" in BROWSER
for suite in (
    "test_transitions.py", "test_coordinated_fades.py",
    "test_history_row_maintenance.py", "test_player_settings_regression.py",
    "test_asset_build_modes.py",
):
    assert BROWSER.count("python3 gallery/tests/" + suite) == 1, ("Suite duplicated or missing", suite)
# All unchanged full-build and lightweight original scripts remain mandatory.
for broken in (
    expected_matrix - {("full", "history-row-maintenance", "gallery/Gallery-current.html")},
    expected_matrix - {("lightweight", "player-settings-regression", "gallery/Gallery-development.html")},
):
    assert broken != expected_matrix and not set(observed_matrix) == broken
print("PASS mandatory nine-shard full browser regression preserved with strict all-success aggregate")

# A2 native macOS jobs must start only after exact-commit original browser
# regression, then actual Electron on macOS, then ad-hoc-signed DMG packaging.
# All original independently required browser release semantics stay untouched.
A2_DEVELOPER = (ROOT / ".github/workflows/gallery-standalone-mac.yml").read_text()
A2_PACKAGE = (ROOT / ".github/workflows/gallery-a2-local-package.yml").read_text()
GATE = (ROOT / "gallery/standalone-mac/await-workflow.py").read_text()
for wf in (A2_DEVELOPER, A2_PACKAGE):
    assert "  actions: read" in wf and "  contents: read" in wf
    assert "  actions: write" not in wf
    assert "continue-on-error:" not in wf
    assert "gallery/standalone-mac/test_await_workflow.py" in wf
    assert "gallery/standalone-mac/test_browser_proof.py" in wf
    assert "browser-proof.py --max-wait-seconds 2700" in wf
    assert "await-workflow.py --workflow gallery-transition-ui.yml" not in wf
    assert "ref: " + chr(36) + "{{ github.sha }}" in wf
assert "  browser-regression-gate:" in A2_DEVELOPER
assert "  workflow_dispatch:" in BROWSER
assert "  workflow_dispatch:" in INTEGRITY
assert "gallery/standalone-mac/**" in A2_PACKAGE
assert "gallery/mac-local-test/**" in A2_PACKAGE
assert "gallery/standalone-mac/**" in A2_DEVELOPER
assert "gallery/mac-local-test/**" in A2_DEVELOPER
ad, ap = push_paths(A2_DEVELOPER), push_paths(A2_PACKAGE)
for path in a2_native:
    assert triggers(ad, [path]), ("Mac-only code must run native Electron", path)
    assert triggers(ap, [path]), ("Mac-only code must run signed-DMG verification", path)
for path in ("gallery/standalone-mac/README.md",
             "gallery/mac-local-test/README.md",
             "gallery/standalone-mac/docs/notes.md"):
    assert not triggers(ad, [path]), ("Mac Markdown launched Electron", path)
    assert not triggers(ap, [path]), ("Mac Markdown launched packaging", path)
assert triggers(ad, [".github/workflows/gallery-standalone-mac.yml"])
assert triggers(ap, [".github/workflows/gallery-a2-local-package.yml"])
assert ".github/workflows/gallery-transition-ui.yml" in BROWSER
assert "    needs: [source-and-ipc, browser-regression-gate]" in A2_DEVELOPER
assert "    runs-on: xcode-27" in A2_DEVELOPER
assert "  electron-verification-gate:" in A2_PACKAGE
assert "await-workflow.py --workflow gallery-standalone-mac.yml" in A2_PACKAGE
assert "    needs: [source-and-checkpoint, electron-verification-gate]" in A2_PACKAGE
assert "    runs-on: xcode-27" in A2_PACKAGE
assert "ALL_EXACT_RUNS_FAILED" in GATE
assert "head_sha" in GATE and "head_branch" in GATE
assert "workflow_dispatch" in BROWSER
print("PASS A2 native ordering: original browser then real Mac Electron then DMG; no native runner before exact pass")


# Prevent fingerprint proof from broadening to canonical or release content.
A2_PROOF = (ROOT / "gallery/standalone-mac/browser-proof.py").read_text()
A2_PROOF_TEST = (ROOT / "gallery/standalone-mac/test_browser_proof.py").read_text()
for required in (
    "REQUIRED_BROWSER_SHARDS_MISSING", "INCOMPLETE_GIT_TREE",
    "REQUIRED_BROWSER_INPUT_MISSING", "BROWSER_SHARD_NOT_SUCCESSFUL",
    "FAILED_EXACT_BROWSER_REGRESSION", "protected_git_fingerprint_sha256",
    "INCOMPLETE_BROWSER_JOB_SET", "BRANCH_HEAD_CHANGED_OR_STALE_CANDIDATE",
):
    assert required in (A2_PROOF + A2_PROOF_TEST), ("Missing fail-closed browser proof", required)
for key in ("gallery/Gallery-current.html", "gallery/Gallery-development.html",
            "gallery/checkpoints/current.json",
            ".github/workflows/gallery-transition-ui.yml",
            ".github/actions/gallery-browser/action.yml"):
    assert key in A2_PROOF
assert "workflow_dispatch" in BROWSER and "gh workflow run gallery-transition-ui.yml" in PUBLISHER
assert "python3 gallery/standalone-mac/browser-proof.py" in A2_DEVELOPER
assert "python3 gallery/standalone-mac/browser-proof.py" in A2_PACKAGE
print("PASS A2-only reuse of fingerprint-matched full browser results; exact published-build and full browser suites remain mandatory")


# Exact-source A2 appearance opt-in regression. This is intentionally a real
# disposable build test, not a bypass of the complete browser proof. The
# source/test change triggers a fresh original nine-shard browser regression
# on the exact commit, restoring legitimate protected-input evidence after
# the approved isolated appearance-preview scripts changed that fingerprint.
import hashlib
import subprocess
import sys
import tempfile

assert triggers(bp, ["gallery/tests/test_ci_trigger_policy.py"]), (
    "This test-only correction must trigger complete exact-commit browser CI"
)
assert not triggers(bp, ["gallery/standalone-mac/build-ui.py"]), (
    "A2-only changes must not silently trigger or weaken original browser CI"
)
source_paths = [
    ROOT / "gallery/src/styles/28-unified-headers-and-history-frame.css",
    ROOT / "gallery/src/js/19h-bootstrap.js",
    ROOT / "gallery/Gallery-current.html",
    ROOT / "gallery/Gallery-development.html",
    ROOT / "gallery/checkpoints/current.json",
]
before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
with tempfile.TemporaryDirectory(prefix="gallery-a2-appearance-gate-") as directory:
    from pathlib import Path as _Path
    ordinary = _Path(directory) / "normal.html"
    accepted = _Path(directory) / "accepted.html"
    cmd = [sys.executable, str(ROOT / "gallery/standalone-mac/build-ui.py"),
           "--mode", "development", "--output"]
    subprocess.run(cmd + [str(ordinary)], check=True, capture_output=True, timeout=90)
    subprocess.run(cmd + [str(accepted), "--appearance-preview"],
                   check=True, capture_output=True, timeout=90)
    baseline = ordinary.read_bytes()
    candidate = accepted.read_bytes()
    assert baseline != candidate, "Appearance opt-in produced no real change"
    assert b"gallery.previewAppearance.mode" not in baseline, "Default A2 renderer unexpectedly changed"
    assert b"gallery.previewAppearance.mode" in candidate, "Accepted appearance mode selector missing"
    assert b"data-gallery-tint" in candidate, "Accepted tint selector missing"
    assert b"gallery-a2-integrated-window" in baseline
    assert b"gallery-a2-integrated-window" in candidate
after = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
assert before == after, "Disposable A2 rehearsal modified authoritative Gallery files"
print("PASS opt-in A2 Revision 06 appearance rehearsal, existing A2/default HTML untouched, complete exact-commit browser CI still required")
