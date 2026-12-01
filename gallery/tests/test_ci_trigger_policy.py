#!/usr/bin/env python3
"""Fail-closed synthetic GitHub push-path regression for Gallery.

Only documentation-only pushes may bypass the expensive original browser
regression. This test runs in the independent required integrity workflow.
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
    assert "await-workflow.py --workflow gallery-transition-ui.yml" in wf
    assert "ref: " + chr(36) + "{{ github.sha }}" in wf
assert "  browser-regression-gate:" in A2_DEVELOPER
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

