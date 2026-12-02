# Gallery standalone macOS — A2 development shell

Development-only, NOT a packaged release, DMG, Mac user acceptance, or a
replacement for the verified full/lightweight HTML checkpoint.

This is a distinct Electron app which loads Gallery's approved modular HTML
interface through the existing deterministic builder. It does NOT run
StrawVerse, its database migrations, Express server, provider extensions or
MPV. No network resources are loaded. The trusted Electron main process
initializes only its own Gallery-owned store under
macOS Application Support / Gallery-Standalone-Development. No StrawVerse
library is detected, imported or modified.

## Fast interface iteration

On a development Mac with Node 24, Python 3 and Electron dependencies installed,
run from this folder:

    npm install --no-audit --no-fund
    npm start

Cmd+R -> Reload Gallery Interface rebuilds the interface from the latest
canonical modular files in gallery/src into a disposable temporary HTML
file and reloads that file in the existing Electron window. No new DMG,
new app identity, new database or native shell repackage is needed.
Styles, themes, icons and standard UI source changes therefore flow through
on reload after the usual source approval and preview checks. Python is used
only for the development-time build; distributable app packaging is a later,
separately approved scope.

The A2 build-only overlay in build-ui.py is fail-closed and isolates:
- zero fictional catalogue/history/downloads in live data mode;
- no mock providers, network streaming or pretend episode availability;
- read-only Gallery-owned Library and visible Watch History via
  gallery.snapshot.v1 and strict main-frame-authorized IPC;
- neutral non-clickable real title cards until episode detail/playback works;
- an explicit small A2 development-status indicator;
- the separately verified standalone browser demonstration remains unmodified.

Live Gallery data is capped at 40 rows per collection for this first vertical
slice, not a complete paginated library yet. UI-only edits don't change SQLite
data. The renderer cannot write database rows or access Node.js/filesystem.

### Verification

Run the static/checkpoint builder and host tests:

    python3 gallery/tools/build-gallery.py --check
    python3 gallery/standalone-mac/build-ui.py --output /tmp/gallery-a2-test.html --mode development
    node --test gallery/standalone-mac/host.test.cjs

GitHub's dedicated A2 workflow additionally runs a real macOS 27 ARM64 Electron
window against disposable empty and populated Gallery-owned SQLite fixtures,
then verifies exact committed Gallery checkpoint and existing original browser
regressions independently. The Mac smoke is not evidence that a distributable
Gallery.app or user database import has been verified.

No release check gates are bypassed. The old full HTML checkpoint and user
approved appearance remain authoritative; A2's source adaptation is not
committed to gallery/src or either generated deliverable.

## 2026-12-01 — Real Mac user review: Discover-first, reload frame flash and search motion

The user liked the first integrated native window but reported three A2-only defects:
Library launches instead of the expected Discover page; Cmd+R briefly exposes
the original bordered desktop-preview layout; search expand/retract stutters
in the native draggable header. This is a scoped, provisional A2 correction.

The disposable renderer now selects Discover at startup/reload while loading
Gallery-owned Library and visible History safely in the background. The native
body class is seeded directly in the disposable **source template** before
style/layout, so a reload cannot paint an interim outer browser-preview frame.
Native-only search changes from width/padding layout transitions to a fixed-size
right-anchored clip-path reveal (same 320ms ease and reduced-motion behavior);
the native search field is always `no-drag`. Canonical Gallery source and
published full/lightweight HTML remain unchanged. Actual macOS performance and
user visual inspection still need validation; smoke tests verify fixed search
width, selected tab/visible panel, secure data, native modes and reload.

### 2026-12-01 — Native macOS Reduce Motion smoke correction

The first sequential CI run proved browser gating before actual Electron runner
allocation (browser `46751681646` PASS; actual Mac job `143029541827` ran).
The Mac smoke then failed at an overly strict assertion expecting computed
search transition `clip-path`, though native A2 CSS explicitly sets
`transition:none` when macOS Reduce Motion is enabled. The DMG gate correctly
blocked packaging. This test-only correction differentiates normal/reduced
motion using the renderer's actual `matchMedia`: normal motion requires
`clip-path`; reduced motion requires `none`. Both require clipping, stable
search width, no animated width transition, state, original safe database and
reload tests. There are no native CSS or canonical HTML changes, no skipped
test and no unconditional runner rerun.

### 2026-12-02 — Native search capsule specificity and non-layout reveal

Real macOS Electron job `143056227473` in original run `46759472429`
on candidate `64b7ce888555eb82e1ba231ed19614798db67ed3` failed with
`SMOKE_FAILURE search reveal must not resize its field`. Independent browser
`46759472454` and integrity `46759473852` passed. The DMG gate in run
`46759472381` correctly blocked packaging; no earlier job was rerun.

**Source diagnosis:** Canonical, late-loaded G1 themed search styles
`body[data-theme] #header-search .header-search-field` and its open-state
variant use an ID selector and animate `width:0` to capsule width. The prior
isolated A2 selector `body.gallery-a2-integrated-window .top .header-search
.header-search-field` used only classes, so it lost the CSS cascade even
though the A2 stylesheet was appended after G1. The native search therefore
still animated width, matching the native test failure and user-reported
stutter. This was an A2-only override issue; the canonical source is intact.

The corrected disposable A2 native CSS now uses
`body.gallery-a2-integrated-window[data-theme] #header-search
.header-search-field` for the *closed* state and a higher-specificity
`#header-search.is-open` counterpart. Both states require identical
nonzero `width:max(0px,calc(var(--g1-capsule-width) - 40px))` and padding.
The same native/G1 capsule background, colors, button placement, right
anchoring and 360ms easing remain; only the inner search field becomes a
right-to-left clip-path reveal, with `transition:none` in Reduce Motion.
Neither the canonical G1 styles nor generated HTML are edited.

Existing actual Mac Electron and packaged-GUI tests still require stable
field widths on open/close, reduced-motion correctness, native header
security, Discover-first navigation, reload, Fill/Full Screen and unmodified
read-only data. Failure messages now include closed/open computed width,
padding and transition values. The package staging test also checks the
ID-specificity and equal width/padding contract before any native allocation.
A new exact commit requires all independent browser, checkpoint, Mac
Electron and DMG checks; real-device visual confirmation remains pending.

### 2026-12-02 — Approved fingerprint-verified Mac-only browser-proof gate

The original browser regression still runs with all nine unchanged full and
lightweight suites plus subtitle/asset parity on any canonical Gallery,
publisher, checkpoint, builder or browser-test change, and on explicit
workflow_dispatch for exact published releases. On a *provisional A2-only
push*, the standalone Mac workflow and the signed-DMG workflow may omit
redundantly repeating those unchanged browser tests, **only** when
`gallery/standalone-mac/browser-proof.py` proves that every protected Git
blob/mode/path/type matches a previous successfully completed original
browser regression (nine independent success jobs and strict aggregate).
Previously failed or running exact browser tests cannot be bypassed.
Truncated/unavailable Git trees, changed protected inputs, missing prior
proof, wrong ancestry, stale HEAD or GitHub errors fail closed. No write
token, no workflow dispatch, no retries. The physical A2 macOS Electron
GUI and packaged signed DMG tests remain mandatory and sequential on the
current exact SHA. A2-native renderer changes now trigger both native
workflows; the package no longer requires an unrelated native test file
change to be selected by GitHub paths. The original independent published
HTML and checkpoint safeguards remain authoritative and unchanged.

### 2026-12-02 — Fingerprint gate integration passed; final A2-only demonstration pending

The CI infrastructure commit `4a1854a` passed exact original nine-shard
browser `46771380121`, independent checkpoint integrity `46771380076`,
real macOS Electron `46771380079`, and signed packaged macOS GUI
`46771380098` without retry. A2's complete native DMG is available as
GitHub artifact `15553609734`, is ad-hoc signed and NOT notarized, and
must still undergo user-side visual testing. All original Gallery source
and generated HTML/checkpoint blobs remained identical to the accepted
baseline.

This confirms the new workflow definition and native build, but not yet
the skipped-browser fast path: because that commit edited the original
browser workflow, GitHub correctly ran nine shards. A subsequent
A2-only test hardening commit exercises the new GitHub path filter and
strict `PASS_REUSED_BROWSER` on a prior verified identical protected Git
tree, preserving original browser coverage for true Gallery releases.
