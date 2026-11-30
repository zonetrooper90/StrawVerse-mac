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
