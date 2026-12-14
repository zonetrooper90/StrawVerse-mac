# A2 native player integration — scoped development handoff (2026-12-14)

Status: **architecture/test inventory only; application integration NOT implemented or verified**.

## Observed verified starting point

- Development branch `gallery/development-clean`; local Mac A2 packaged source at `gallery/mac-local-test/local-playback.cjs` uses an injected `<video controls>` overlay, exposed only after explicit user file picker selection.
- User physically confirmed MP4 playback and same-document Cmd+R (packaged source commit `2299c0406f264817999750c44515ad0db83f6ec3`). Mac app uses exact-URL, tokenized, loopback read-only media serving and preserves source isolation.
- Existing canonical Gallery player implementation lives in `gallery/src/js/11b-player-page.js`, `11e-player-subtitles.js`, `11g-player-playback.js`, `11h-player-controls.js` and related source CSS. In particular `11e` selects browser TextTracks and supports Off, track choice, last language and playback speed; this is UI logic, **not** proof that SRT or ASS subtitle files work in the A2 Mac app.
- Canonical subtitle converter tests in `gallery/tests/subtitles.test.cjs` cover SRT to WebVTT conversion, existing WebVTT, invalid data and cue timing; those tests do not establish native A2 subtitle pickers, rendering, ASS styling or actual user subtitles.
- Native A2 `local-playback.cjs` currently does **not** mount the canonical player; its system controls must not be presented as accepted canonical Gallery controls.
- No approval to import StrawVerse DB, scan folders, persist permissions, write history, integrate external providers, change release checkpoint, or silently change player appearance.

## Approved immediate direction from user

Reuse the existing Gallery control layout/semantics and the working Mac selected-file transport. Prioritize a truthful subtitle compatibility investigation and regression tests before claiming user-ready playback. Preserve accepted native Rev06 header, toolbar, window modes, native Quit, same-document reload, loopback authorization, and read-only Gallery database.

## Implementation stages and acceptance tests

1. **Integration boundary**: build the A2 staged UI from modular Gallery source; isolate the existing player session/control component for an explicitly selected local media URL rather than inject a second independently styled player. Keep all canonical/generated HTML untouched. Preserve current selected-file loopback route and no network/file access for the renderer. Prevent cross-document reload and stale media session leakage.
2. **Control parity**: prove on the *packaged real macOS runner* that play/pause, both seek controls, timeline dragging, duration/time, volume/mute/unmute last audibility, speed selection, keyboard/focus and back behavior operate on the selected media. Retain the canonical approved hover, motion, accessible names, optical alignment and reduced-motion behavior. Verify blank/canceled picker creates no media listener or server.
3. **Subtitles by format**: start with a separately explicitly selected, read-only SRT or WebVTT sidecar; convert valid SRT to WebVTT using validated conversion and attach as a controlled TextTrack. Verify Off/on, language/selection persistence during player settings, cleaning up tracks on Back/new selection, basic cue timing and Unicode. Malformed files fail closed and never affect video playback. Determine a supported ASS/SSA renderer and visual fidelity with representative anime samples *before* declaring ASS supported; do not strip positioning/fonts/karaoke and call that correct.
4. **Mac user review**: use real subtitle-bearing anime sample(s) chosen by the user for language switch, sync after seeking, styling, and clean Quit/reload. Hosted synthetic video is not a substitute for this user observation.

## Hard verification gates

Each staged A2 code candidate needs focused tests, source/checkpoint validation, exact protected browser-fingerprint gate, actual macOS Electron smoke, ad-hoc-signed DMG and packaged GUI plus clean shutdown on the same SHA. Both canonical full/light HTMLs and the immutable `2026-11-29-player-volume-controls-accepted` checkpoint remain unchanged. No promotion or numbered release without separate scoped approval and original full verification gates.

**Implementation blocker at this point:** The existing A2 `live-adapter.js` intentionally disables fictional detail/playback navigation and currently models Gallery-owned library data as read-only cards. The canonical player relies on playback route/session state and a desktop bridge that A2 does not yet expose. A route-scoped selected-local-file adapter must be designed and tested; simply making the overlay resemble the old player would duplicate functionality and risk reintroducing media shutdown/reload defects. No application source edit or package has been made by this documentation record.

## 2026-12-14 — Scoped canonical-controls A2 integration candidate (verification pending)

User explicitly asked to proceed. The staged-only code candidate now mounts the existing modular player page and calls the existing `initializePlayer()` controls through the trusted ⌘O selected-file route. The previous native-only separate overlay is removed. The existing loopback file scope, A2 private profile and immutable Gallery release remain unchanged. The packaged native smoke is strengthened to exercise Gallery UI play/pause, seek, skip, volume/mute restore and settings speed on real H.264. This is **not** a verified build until exact GitHub checks succeed, and no subtitle sidecar is implemented yet. Follow-on subtitles and actual-Mac visual review are distinct future steps.
