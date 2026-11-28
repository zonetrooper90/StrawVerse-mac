# Gallery renderer-independent integration — first stage

Status: **isolated read-only contract only; not connected to the released Gallery HTML or the Mac application**.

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

## Next stages (not implemented by this commit)

1. Add a **trusted, authenticated, session-scoped transport** for this contract; prefer a narrow Electron IPC bridge or a genuinely loopback-only, authenticated host API usable by non-Electron renderers. Verify request origin/authorization, no unauthorized cross-origin access, errors/timeout, pagination, and session teardown. Keep live demo state separate.
2. Connect one Gallery development screen to real data, with explicit disabled/fallback behavior. Preserve all approved Gallery visuals, motion, six themes, source-first generation and full release safeguards; do not mutate history while merely browsing.
3. Build a **separate Rune proof-of-concept** consuming identical JSON fixtures and compare with Electron on Apple Silicon using startup latency, memory, scroll/frame smoothness, keyboard/accessibility, visual parity, and rebuild effort.
4. Evaluate **Rune native player vs existing MPV** independently using real representative legal test media: supported HLS, MKV/WebM, external/embedded subtitles, audio switching, seeking, codec handling, error recovery and distribution. The Rune proof does not authorize replacing MPV.

This stage intentionally does not touch `gallery/src/`, either tracked generated HTML, media assets, Electron startup, backend routes, native Mac packaging, workflows, tests outside this isolated folder, checkpoint pointers, or immutable archives.
