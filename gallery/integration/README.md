# Gallery renderer-independent integration — first stage

Status: **renderer-neutral read-only contract and opt-in developer-only Electron data window; not connected to the released Gallery HTML or packaged Mac application**.

Approved direction: the current Electron/HTML Gallery should be able to consume the same typed application data contract as a potential future Rune/Rust renderer. This is the first deliberately small implementation step, **not** a framework migration.

## Contract v1

`snapshot.cjs` exports `readSnapshot(db, {limit})` for the desktop's already-initialized `node:sqlite` DatabaseSync instance. It returns plain JSON-compatible values:

- `contract: "gallery.snapshot.v1"`
- `library`: title ID, display title, status, provider, description, safe HTTP(S) poster URL, MAL ID and watched/total episode counts
- `watchHistory`: record ID, stable media ID, title, episode number, current/duration seconds, completion, timestamp, audio preference and provider

Limits default to 40 and are strictly restricted to integers 1–100. The SQL comprises only two fixed, parameterized SELECT statements against `Anime`, `MyAnimeList` and visible `WatchHistory`. All fields are normalized for a renderer-neutral JSON contract. The reader performs **no** schema migration, maintenance, filesystem read, backend launch, network connection or mutation. Invalid rows are omitted, not silently mapped to demo identities. The UI must escape untrusted title/description strings when rendering; this module does not emit HTML.

**Do not use the legacy `/api/list/Anime/local` endpoint as the read-only bridge:** it can remove missing-folder entries and invoke migration logic. Do not expose `readSnapshot` directly to an untrusted window. In particular, the currently running Electron/Express server binds without an explicit loopback-only host and some Electron windows have `webSecurity:false`; merely adding an unauthenticated GET route is **not** safe.

## Tests

`node --test gallery/integration/snapshot.test.cjs`

Nine tests cover fixed SELECT-only query contracts, visible-only history, invalid input and identity, blocked local/credentialed URLs, number normalization, empty results and a real disposable in-memory SQLite fixture with an unchanged watch-history row count. The tests do **not** connect to any user's database. These are isolated functional tests, not an integrated macOS app acceptance test.

## Stage 2 — Opt-in development-only Electron connection (implemented, Mac smoke test pending)

This repository now includes a developer-only `preview-host.cjs` that creates a **dedicated, sandboxed window** and binds a single read-only IPC channel `gallery:read-snapshot:v1`. Its responses use the unchanged `gallery.snapshot.v1` contract above. The existing Electron/React window and Gallery full/lightweight standalone HTMLs are not modified.

Run the developer application on macOS, with a working existing StrawVerse development setup:

```sh
cd electron
npm start -- --gallery-data-preview
```

The regular StrawVerse window opens as before and an additional **Gallery — real-data connection** diagnostic window should appear. Its catalogue and Watch History data come from the initialized local app database; a refresh reads again, without any write or filesystem maintenance action. If the database isn't initialized or an error occurs, the window displays a generic error and leaves all data untouched.

**Safety:** The preview is gated by `process.platform === "darwin"`, `!app.isPackaged`, and the explicit `--gallery-data-preview` argument. The extra code path is not available in packaged builds and no additional file is bundled into production. The window uses `sandbox:true`, `contextIsolation:true`, `nodeIntegration:false`, `webSecurity:true`, a private in-memory partition, denied permissions, blocked navigation and popups, a restrictive CSP, and an exact sender-window/main-frame/local-file authorization check. The IPC handler is removed when the window closes. No unauthenticated HTTP endpoint, new proxy, remote calls or production renderer privileges are introduced. The preview creates no artwork or persistent local storage.

`node --test gallery/integration/*.test.cjs` checks both the SQLite contract and isolated Electron window/IPC authorization with mocks. The additional GitHub workflow `gallery-readonly-integration.yml` runs these focused tests on changes to this code. The disposable-fixture Electron smoke passed on GitHub macOS 27.0.1 ARM64 in run 46320621545; **an actual developer Mac with a populated local database is still unverified**. This is not a full Gallery UI release. This is not yet a full Gallery UI with live data.

## Stage 3 — Connected catalogue and history development screen (candidate; independent checks pending)

The exact same opt-in, sandboxed developer-only `preview.html` window now presents
a two-panel read-only **Anime catalogue / Watch History** display using the
unchanged `gallery.snapshot.v1` contract and existing trusted-frame IPC.
It shows the title, provider/status, known watched/total episode counts and
an inert progress meter when the backend returned bounded numeric progress.
Watch History shows episode number, audio status, duration and playback
progress. There are no clickable titles, playback actions, writes, remote
artwork loads, new data subscriptions, navigation, HTTP server or settings
persistence. Refresh remains the sole interactive control. The view handles
empty and unavailable data without fabricated records, inserting all
provider-controlled strings as text nodes, never HTML.

This is NOT the approved released Gallery UI, and it does not replace the
normal preview's browser-storage history or any of the six approved
themes. No canonical Gallery source/HTML/assets/checkpoint changed.
Synthetic Electron/SQLite CI must pass before this development screen is
considered verified; a *real user's local Mac database* is separate,
unperformed validation. Production IPC/renderer integration, playlist
playback and Movies/Series expansion remain separately scoped.

## Next stages (not implemented yet)

1. Prove the now-implemented **development-only Electron IPC transport** on a real Apple Silicon Mac with an initialized local database. A future production Renderer/Rune host will require its own reviewed authentication/authorization boundary, pagination and explicit packaging checks; the development-only window does not grant production permissions.
2. Connect one Gallery development screen to real data, with explicit disabled/fallback behavior. Preserve all approved Gallery visuals, motion, six themes, source-first generation and full release safeguards; do not mutate history while merely browsing.
3. Build a **separate Rune proof-of-concept** consuming identical JSON fixtures and compare with Electron on Apple Silicon using startup latency, memory, scroll/frame smoothness, keyboard/accessibility, visual parity, and rebuild effort.
4. Evaluate **Rune native player vs existing MPV** independently using real representative legal test media: supported HLS, MKV/WebM, external/embedded subtitles, audio switching, seeking, codec handling, error recovery and distribution. The Rune proof does not authorize replacing MPV.

The developer-only connection changes one guarded Electron startup hook and adds a focused test workflow. It does **not** change `gallery/src/`, either tracked HTML build, approved media assets, backend routes, native Mac packaging, default app startup behavior, existing mandatory workflows, checkpoint pointers, or immutable archives.

## Stage 2b — Real macOS Electron smoke investigation (advisory; result pending)

The repository includes an additive experiment at `gallery/integration/mac-smoke-main.cjs` and
`.github/workflows/gallery-macos-readonly-smoke.yml`. On an actual GitHub-hosted macOS runner,
the workflow installs a **temporary Electron runtime only**, boots a real Electron
`BrowserWindow` using the existing `preview-host.cjs`, and checks the actual
sandboxed preload, IPC response and DOM rendering using a disposable `node:sqlite`
**in-memory** database. It verifies a visible catalogue row, excludes hidden Watch
History, refreshes the UI, confirms record counts unchanged, and checks session
shutdown. SQLite `PRAGMA query_only = ON` also prevents fixture writes after seeding.

This is a **capability test**, not a claim that macOS GUI execution is supported
on every runner. If WindowServer/display access or Electron initialization fails,
preserve the failure evidence and do not claim a native app test passed. The
workflow uploads text-only JSON diagnostics and has a twelve-minute job timeout.
It does not launch the normal StrawVerse application, package a Mac app, access
personal files, alter the released Gallery HTML, create screenshots, or bypass
existing Gallery release verification.

No user Terminal commands are part of this verification. A separate, safe
download-and-open app is needed before real-device acceptance. No Apple Silicon
performance claims, packaging, playback, or user-library compatibility follow from
this smoke test alone.

## Stage 2c — macOS 27 Apple Silicon compatibility smoke (test pending)

The advisory `.github/workflows/gallery-macos-readonly-smoke.yml` now targets
GitHub's **`xcode-27` ARM64 runner** instead of `macos-15`. It reads the **actual**
operating-system version with `sw_vers -productVersion`, fails closed unless the
major version is **27**, and confirms `arm64` before installing the temporary
Electron runtime. `mac-smoke-main.cjs` independently reads the real macOS version,
enforces the expected major, and includes the precise version in its text-only
JSON result alongside the Electron/IPC/database/DOM evidence.

The previous real Electron smoke run
[`46205848566`](https://github.com/zonetrooper90/StrawVerse-mac/actions/runs/46205848566)
was successful on **macOS 15.8.2 ARM64**; that remains historical comparison evidence
and must not be mistaken for macOS 27 coverage. The exact GitHub 27.x point
release is determined only by the new run output: choosing `xcode-27` does
not guarantee **macOS 27.2.1**. Even a passing 27.x test verifies only a
**disposable test-data diagnostic window**, not the packaged application or
the user's exact 27.2.1 Mac. A separate download-and-open Mac validation remains
necessary. The workflow creates no artwork or screenshots and never accesses
personal data or changes released Gallery files.
