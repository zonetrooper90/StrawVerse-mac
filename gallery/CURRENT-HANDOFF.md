# Gallery — Current development handoff (compact)

Updated 2026-12-01. **Locator only, never authoritative evidence.** Every session must fetch `gallery/CHATGPT-INSTRUCTIONS.md` from `gallery/development-clean`, read all six required repository documents and `gallery/checkpoints/current.json`, then verify live HEAD/Actions, source, pointer and any relevant logs. The historic `DEVELOPMENT-STATE.md` and `APPROVED-DECISIONS.md` remain intact; read targeted ranges, not giant excerpts into the chat. Fix any stale entry using GitHub before acting.

## Verified baseline and rapid development

- Branch: `gallery/development-clean`. Historical recovery `gallery/working-2026-11-10-coordinated-fades` is read-only.
- Last independently verified full release pinned by `gallery/development/active-preview.json`: `90794fca14c9a2eeb81da438aeca1edba083d1ff`; checkpoint `2026-11-29-player-volume-controls-accepted`, full 6,979,188 bytes and SHA-256 `0a8b15bc97422cd168150532401bda435ff6369dfc168d22b6090568ebd34482`. Do not infer this release has standalone A2 Option 1 features.
- The isolated changed-UI fast preview was independently proved (33-second historical request); use for *explicitly approved* routine UI iterations. It is not a released HTML build or native Mac smoke. Source-only preview scripts must have exact scope, blob and output checksum contract. Batch visually accepted related changes for full release; require both HTML modes, immutable checkpoint and both exact published-commit workflows at release.
- Parallel mandatory browser matrix (nine strict shards) previously verified in 19m42s; docs-only Markdown changes intentionally trigger integrity but not full browser CI. No duplicate advisory regression or redundant publisher.

## Current task: integrated native macOS window (Option 1)

- User-approved separate A2 isolated standalone Electron native window, integrated real macOS traffic lights, native rounded normal window, no outer HTML gutter/corner cutouts in Fill/Full Screen/tiles, preserve all themes/behavior; requires native and user Mac testing.
- Code candidate `2825ea5374a6d7aa004c0998db93c533af5c2d68`; follow-up documentation-only HEAD at snapshot `ab4b97ebd112dd2d03c246ec19d64a737c5dff13` (always verify current HEAD).
- Existing CI at 2026-12-01 check: integrity `46656712235` SUCCESS; original browser `46656712265` SUCCESS; native signed-DMG `46656712392` FAILED, job `142675350454`, real packaged GUI smoke: `PACKAGED_MAC_WINDOW_MODE_TIMEOUT_normal`, mode still `fill` after maximize/unmaximize even from 820x550 floating baseline on macOS hosted 1024x677 display. Do not retry this deterministic failure. Investigate actual native zoom/unzoom semantics and design strictly equivalent/testable correction within approved Option 1; keep Mac acceptance pending.
- Last signed and user-opened A2 test package predates Option 1: candidate `39f1533c37d7570fe6faca0506fac3a196bd1c7c`; it is not evidence that Option 1 has passed. Do not deliver a failed Option 1 DMG or mark it a milestone.
- No other app/design work should be begun merely because this handoff exists.

## Compact working protocol

1. Read mandatory source documents + this locator; check live HEAD, checkpoint and Actions; inspect failed job logs before any recovery; never duplicate active jobs.
2. Respond briefly: **verified / in progress / blocked**, what changed, precise blocker, next action and only useful commit/run links. During pending CI, use a functioning Check Status button that submits `Check Gallery status.`; include fresh Copenhagen timestamp.
3. Continue the *already approved* bounded scope through safe tests/recovery, not repeated permission prompts. New architecture, feature scope, numbered milestone and image changes still require user approval.
4. Use focused fast previews and a batch full release where applicable, never bypass native macOS package tests, immutable checkpoint, full source reconstruction or independent release gates. Do not promise unattended monitoring.
5. Update this compact locator and append the detailed evidence to the historical state and decisions **in the same docs-only commit where practical**. GitHub remains the source of truth.

## 2026-12-01 correction in progress — native test first-zoom frame

The original Option 1 native package run `46656712392` has definitively FAILED; job `142675350454` remained in `fill` after `unmaximize()` even when its 1260x830-born native window was resized down to 820x550. Source-level/browser and checkpoint checks passed. User authorized fixing this. A distinct new candidate makes **CI-only packaged testing** construct the BrowserWindow at 820x550 from the outset; normal A2 window construction remains 1260x830. The real Mac test still requires actual native Fill and restore, fullscreen, no HTML gutters, original exact floating bounds, IPC isolation and data no-write; no manual setBounds restore, no skipped test. Confirm the new exact commit SHA and new CI results on GitHub (this handoff intentionally contains no speculative success). Last accepted signed A2 package predates Option 1. Do not rerun failed jobs or deliver Option 1 until all new gates pass.

