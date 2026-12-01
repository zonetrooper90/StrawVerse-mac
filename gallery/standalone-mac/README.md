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

