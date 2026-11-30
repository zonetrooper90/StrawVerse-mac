# Gallery Library Diagnostic — one-click Mac test

**Separate temporary development utility, not a Gallery release.** The app
automatically checks StrawVerse's known default macOS database location.
The user does not need to locate, copy, upload, or share database files.

## How to use

1. **Quit StrawVerse completely** (Command-Q, not merely close its window).
2. Open **Gallery Library Diagnostic.app**.
3. Click **Check my StrawVerse library**. The app shows three local counts or
   a generic error. No Terminal and no file picker are required.

The exact default location comes from StrawVerse's current source:
`backend/utils/constants.js:getUserDataPath()` uses
`app.getPath('userData')` and `backend/utils/db.js` appends
`database.db`. On macOS, the configured product name `StrawVerse` maps
to its own directory below Electron's `app.getPath('appData')`.
The standalone diagnostic checks only the exact `StrawVerse/database.db`
and `strawverse/database.db` names beneath that directory. It does NOT
scan arbitrary user folders, infer custom `STRAWVERSE_DATA_DIR`
overrides, or follow symlinked databases or app directories. If no
matching ordinary database file exists, it reports **Not found** and
leaves everything untouched.

## Read-only safeguards

The diagnostic opens the detected original database using SQLite
`readOnly:true`. A transactionally consistent private temporary backup
is written in the system temp directory with SQLite's `backup()`, and
all Gallery v1 SELECT queries run against that backup. On completion
the temporary backup is deleted. There are no INSERT/UPDATE/DELETE
statements, production app startup, database migrations, or maintenance
jobs. The source database file is not written by the diagnostic.
The safe SQLite backup API can account for committed WAL pages. Quit
StrawVerse before inspection to avoid concurrent application updates.

It displays only aggregate counts, capped at 40 for Anime and visible
Watch History: Anime titles, visible history entries, and entries with
playback progress. No titles, identifiers, pathnames, files, artwork,
network calls, telemetry or uploads leave the trusted process. Errors are
generic and fail closed.

The unique standalone Electron app has a sandboxed renderer, exact-frame
IPC authentication, denied permissions/navigation/popups, and restrictive
file-only resource and network policy. It never imports
`electron/gui.js` or runs the StrawVerse backend.

## Verification and download

The dedicated GitHub Actions macOS 27 Apple Silicon build requires
the Node 24 disposable SQLite/WAL and exact installed-directory tests,
checks packaging isolation and signatures, launches the packaged app,
and publishes a 14-day temporary downloadable artifact with exact
commit, archive SHA-256 and file-size provenance.

The temporary app is delivered as a **DMG**, matching the existing StrawVerse macOS packaging workflow, rather than a nested ZIP. The workflow verifies the disk image with `hdiutil verify`, validates the app code seal, and performs a packaged launch check. This distribution change is not a promise that Chrome Safe Browsing will accept the file.

The temporary app is ad-hoc signed, **not notarized**, so macOS
Gatekeeper may require explicit Open authorization. Do not disable
Gatekeeper globally.

Synthetic GitHub tests are not proof for the user's actual macOS 27.2.1
or personal library: the final real-device test requires the user
to click the button and review the local result. No production Gallery
HTML, source, visual decisions, or checkpoint are changed.
