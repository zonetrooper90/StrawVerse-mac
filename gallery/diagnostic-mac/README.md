# Gallery Library Diagnostic — separate temporary Mac test app

Development-only, non-release test. This is a separate application and does not run, install, update, replace, or connect to the released StrawVerse or Gallery app. It has a unique app identity and uses no production startup.

## Use

Quit StrawVerse completely before making a disposable offline backup of its database.db file. Select that backup, not the live database, using the diagnostic's Finder picker. An ordinary file copy made while StrawVerse is running in WAL mode may miss recent history and is unsafe to rely on. The utility does not access any database until the user clicks Choose database copy. A user must provide their own consistent disposable copy.

The main process opens the selected copy with readOnly:true, creates a transactionally consistent private temporary backup with SQLite backup(), reads the unchanged gallery.snapshot.v1 static SELECT queries and deletes its temporary backup. Only three local aggregate counts (up to 40 Anime titles, 40 visible Watch History entries, and entries with progress) or generic failure codes appear. No source database records are modified; a temporary output file is created and deleted. Names, titles, IDs, paths and source database contents are never uploaded, saved in reports or sent to the renderer.

Security: separate sandboxed Electron window and private session, context isolation, no Node integration in renderer, exact-frame authorized IPC, native picker, blocked navigation/popups/permissions/network, strict CSP, no provider/media requests or database maintenance. No normal StrawVerse app, Express server or backend is ever started.

## Verification and download

The dedicated gallery-macos-offline-diagnostic GitHub Actions workflow runs Node 24 disposable SQLite/WAL fixture tests, verifies allowed app source files, packages a separate ad-hoc-signed Apple Silicon Electron app on a real macOS 27 runner, checks the code signature, launches the packaged executable and uploads a 14-day temporary build artifact with commit, SHA-256 and size evidence. An app with ad-hoc signing is not Apple notarized, so macOS Gatekeeper may request explicit Open authorization. Never disable Gatekeeper globally.

Synthetic test results do not prove compatibility with the user's macOS 27.2.1 or actual personal library. The user can report the three counts or generic error without sharing library data. The released Gallery and protected checkpoint are unchanged.
