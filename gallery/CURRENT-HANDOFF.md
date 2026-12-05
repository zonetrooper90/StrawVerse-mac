# Gallery — Current development handoff (compact)

Updated 2026-12-01. **Locator only, never authoritative evidence.** Every session must fetch `gallery/CHATGPT-INSTRUCTIONS.md` from `gallery/development-clean`, read all six required repository documents and `gallery/checkpoints/current.json`, then verify live HEAD/Actions, source, pointer and any relevant logs. The historic `DEVELOPMENT-STATE.md` and `APPROVED-DECISIONS.md` remain intact; read targeted ranges, not giant excerpts into the chat. Fix any stale entry using GitHub before acting.

## Verified baseline and rapid development

- Branch: `gallery/development-clean`. Historical recovery `gallery/working-2026-11-10-coordinated-fades` is read-only.
- Last independently verified full release pinned by `gallery/development/active-preview.json`: `90794fca14c9a2eeb81da438aeca1edba083d1ff`; checkpoint `2026-11-29-player-volume-controls-accepted`, full 6,979,188 bytes and SHA-256 `0a8b15bc97422cd168150532401bda435ff6369dfc168d22b6090568ebd34482`. Do not infer this release has standalone A2 Option 1 features.
- The isolated changed-UI fast preview was independently proved (33-second historical request); use for *explicitly approved* routine UI iterations. It is not a released HTML build or native Mac smoke. Source-only preview scripts must have exact scope, blob and output checksum contract. Batch visually accepted related changes for full release; require both HTML modes, immutable checkpoint and both exact published-commit workflows at release.
- Parallel mandatory browser matrix (nine strict shards) previously verified in 19m42s; docs-only Markdown changes intentionally trigger integrity but not full browser CI. No duplicate advisory regression or redundant publisher.

## Current task: integrated native macOS window (Option 1) — GitHub verified, user Mac review pending

- **Code commit** `2a7c0312911050e53405bb389edd59d96bbc9ebb`; active branch may have newer *docs-only* commits; always verify live HEAD.
- User-approved separate A2 isolated standalone Electron native window, real macOS traffic lights, rounded floating native frame and no HTML gutters/corner cutouts in Fill/Full Screen/tiles; macOS owns outer clipping. Do not equate macOS runner tests with user visual approval.
- **All exact code-commit checks PASS attempt 1 (2026-12-01):** independent checkpoint integrity `46663032745`, nine-shard strict original full/lightweight/subtitle browser gate `46663032269`, standalone Electron security/real macOS ARM64 `46663032529`, and packaged native macOS 27 ARM64 ad-hoc-signed DMG `46663032282` (job `142697889318`). No old failed jobs were restarted.
- The packaged GUI smoke independently proved 820x550 initial floating window, real 1024x677 native Fill, restore exactly to original (x=60,y=70,width=820,height=550), separate true 1024x768 Full Screen, restored normal state and reloaded interface. All inspected renderer surfaces are full-bleed, zero extra HTML radius, original traffic-light header offset; read-only isolated data unchanged.
- **Downloadable temporary Mac test artifact:** GitHub artifact `15496816036` (run `46663032282`), ad-hoc-signed and not Apple-notarized. Inner DMG `Gallery-A2-Local-Test-0.0.0-test.1-arm64.dmg` = 121,514,335 bytes, SHA-256 `a4aeff3b7cdf910878d608a107ff1b8f53004a4395001de9bfeb5f17eff115b0`; archive created 2026-12-01 14:17 UTC; expiry 2026-12-15 14:17 UTC. The assistant recovered the exact DMG and verified its SHA; sandbox download in the conversation is optional and not a durable GitHub URL.
- **Next:** user should open this *temporary* App on their own Mac and visually check floating, Fill, True Full Screen, tile and restore; release remains provisional. Last verified canonical HTML/checkpoint remains `2026-11-29-player-volume-controls-accepted` and is unaffected by A2.

## Compact working protocol

1. Read mandatory source documents + this locator; check live HEAD, checkpoint and Actions; inspect failed job logs before any recovery; never duplicate active jobs.
2. Respond briefly: **verified / in progress / blocked**, what changed, precise blocker, next action and only useful commit/run links. During pending CI, use a functioning Check Status button that submits `Check Gallery status.`; include fresh Copenhagen timestamp.
3. Continue the *already approved* bounded scope through safe tests/recovery, not repeated permission prompts. New architecture, feature scope, numbered milestone and image changes still require user approval.
4. Use focused fast previews and a batch full release where applicable, never bypass native macOS package tests, immutable checkpoint, full source reconstruction or independent release gates. Do not promise unattended monitoring.
5. Update this compact locator and append the detailed evidence to the historical state and decisions **in the same docs-only commit where practical**. GitHub remains the source of truth.

## 2026-12-01 real-device feedback — next A2-only correction

User likes native integrated A2 appearance but reports initial Library instead
of expected Discover, momentary framed preview during Cmd+R, and stuttering
search expand/retract. Prior A2 Library-first startup decision is superseded
by latest user preference only for A2. A scoped new candidate is being made:
select Discover on A2 startup/reload while still reading private Library/history;
preseed `gallery-a2-integrated-window` into *disposable* source HTML template
before paint; keep fixed search field geometry with GPU-friendly right-to-left
clip reveal (same 320ms curve and reduced-motion/no-drag), not width+padding
animation. Keep prior Option 1 native behavior/tests, main Gallery untouched.
This handoff documents intent, not verified correction. Check GitHub HEAD and
actual new independent browser/integrity + real Mac Electron/package results
before claiming success; physical Mac visual acceptance still required.

## 2026-12-01 — Sequenced A2 Mac verification candidate, CI outcome must be checked

After A2 UI commit `97ef1c87594dadbecdc29c5fcf9cc7f9a06be5b5`, browser `46746436564` and integrity `46746436578` passed, but native Mac Electron `46746436543` (job `142997653622`) and signed-DMG `46746436540` (job `142997727280`) were canceled waiting for xcode-27 allocation. The user approved sequential native CI: fast Ubuntu preflight remains; original independent nine-shard browser regression first on exact SHA; real Mac Electron next; real signed DMG package last. Two A2-only workflows now use a bounded, fail-closed read-only GitHub REST gate and negative unit/contract tests; original browser/integrity workflows are unchanged. Mac job allocation must not start before its exact prerequisites pass. This does not guarantee runner availability or count as native verification. Confirm new commit, run/job IDs, timestamps, strict browser and independent integrity outcomes, and native pass before delivering a revised A2 DMG. User review for Discover-first startup, reload flash and stuttering Search remains open.

## 2026-12-01 — Sequenced Mac test reached runner, exposed reduced-motion smoke mismatch

Sequencing candidate `1f90cca1ff921bd3ae025bb6df634ff4423a73a0`: browser `46751681646` PASS; integrity `46751681614` PASS; native Mac job `143029541827` in run `46751681820` obtained an actual xcode-27 runner **after** browser gate, but failed a deterministic new smoke assertion expecting computed CSS `clip-path` transition when returned `none`. A2 native CSS intentionally disables animation for macOS Reduce Motion. DMG dependent run `46751681727` failed closed in gate job `143016570831`; native packaging skipped (not a failed DMG). No retries. Scoped test correction checks `clip-path` for standard motion, `none` for reduced motion, and always enforces stable geometry, drag regions, state, data and native mode transitions. The next code candidate remains provisional until exact-commit browser/integrity + real Electron + signed-DMG success and real user visual review. Confirm live GitHub status; this note is not verification.

## 2026-12-02 — A2 native Search CSS specificity corrected; verify new candidate

On `64b7ce888555eb82e1ba231ed19614798db67ed3` original browser `46759472454` and integrity `46759473852` passed; real Mac Electron job `143056227473` in `46759472429` failed deterministically at stable Search field width. DMG `46759472381` correctly blocked signing. CSS diagnosis: canonical G1 `body[data-theme] #header-search ...` ID selectors animate width; prior A2 native class-only selectors lose specificity, so field still resizes. Approved A2-only correction strengthens the native field's selector in both states to override the G1 rules, keeps both width and padding identical and preserves capsule and right-to-left 360ms clip reveal and reduced-motion behavior. Native tests retain strict geometry and now log values on failure, source staging guards higher specificity. No canonical source/HTML/assets/checkpoint change. Check new exact GitHub candidate and browser/integrity/real Mac Electron/packaged DMG runs; user still needs to visually approve fixed Discover startup, reload flash and Search stutter on actual Mac.

## 2026-12-02 — Approved A2-only fast browser proof; cutover pending independent evidence

The user approved isolating temporary Mac-only development from redundant unchanged nine-shard browser runs. For `gallery/standalone-mac/**` or `gallery/mac-local-test/**` and only related A2 CI/doc changes, the native pipeline can reuse a previous **successful original complete browser run** *only* after checking the exact Git tree fingerprint of every non-Mac browser input (canonical source, both HTMLs, checkpoint, original tests/workflow/action, etc.), full nine-shard/aggregate results and branch ancestry. Actual native macOS Electron and signed-DMG smoke remain mandatory, sequential, and on current exact A2 SHA. Failed or pending exact-commit browser runs take precedence; all unknowns fail closed. For any shared Gallery code/build or release change, retain original full browser regression and publisher's independent exact-release browser/integrity gates. This is a separate narrow A2 infrastructure change, not lightweight-first publisher migration.

Prior candidate `2dcdce6876c471552aaf051c243604eda307eada` had running browser `46768064964`, developer Mac `46768065344`, package `46768065019` when cutover was prepared. Do not push new workflow commit until ALL prior runs completed. Verify new cutover exact SHA, independent checkpoint integrity, original browser, actual Mac Electron and packaged DMG; afterward demonstrate one A2-only test push is safely fingerprint-reused without browser being triggered. User physical Mac review of Discover, reload frame and Search smoothness remains pending. These notes are intent, not CI success.

## 2026-12-02 — Infrastructure cutover passes all exact checks; A2-only reuse proof pending

Commit `4a1854a0657e681e2279f3c20ae5ec5590361c73` PASSED original 9-shard full browser regression `46771380121` + aggregate `143095711491`, integrity `46771380076`, actual macOS-27 Electron `46771380079` (job `143095812661`) and signed native-package GUI test `46771380098` (job `143096531490`). Temporary tested DMG artifact `15553609734`, inner 121,517,015 bytes SHA-256 `17d610814848381e91647cd771638800106f8530875b89c4751db30403ca1d26`, NOT notarized/release. All original release HTML/assets/checkpoint Git blobs unchanged. The final approved isolated proof is a Mac-only `gallery/standalone-mac/test_browser_proof.py` strengthened-negative-tests commit plus docs: ensure GitHub omits original browser workflow and new native gate shows `PASS_REUSED_BROWSER` for matching protected Git tree, then real Mac Electron and packaged DMG pass sequentially. Do not blind rerun existing runs. User physical Mac review of Discover first boot, Cmd+R background flash and Search smoothness remains pending.

## 2026-12-03 — New A2 native header candidate; verify GitHub

User approved next **temporary A2 Mac** prototype: 70px single-row native
header; no in-window logo/name/version; truly centered three-tab navigation;
icon-only navigation below 1100px with retained labels for accessibility;
14px matching outer margins, native traffic lights vertically aligned to
toolbar, and original right button spacing; responsive Search clip reveal
must not overlap center tabs. Native normal/Fill/fullscreen, all themes,
secondary pages, source/HTML/assets/checkpoint and security unchanged.
Base SHA `842c022076fb5f7ebf55541208e54b06361044af`. Require exact-commit integrity, A2 fingerprint browser
proof, real macOS 27 ARM64 Electron smoke, signed DMG packaged GUI smoke,
and real user Mac review. These are **pending**; inspect current remote state
before retrying or claiming any installer verified.

## 2026-12-03 — A2 narrow/wide native test assumption correction (pending verification)

Mac Electron retry on single-row header commit `4d885149cd16a620382ef61908d93a5d494b723d` obtained real macOS 27 ARM64 and failed in job `144526064045` (`47179595252` attempt 2): `SMOKE_FAILURE wide navigation labels should be visible`. Mac hosted renderer can be narrower than requested 1260px; labels are **intentionally icon-only at CSS viewport <= 1100px**. The first runner queue attempt cancelled; DMG run `47179595265` correctly blocked. User approved a narrowly scoped **smoke-test-only** correction checking actual width, and explicitly exercising both responsive CSS modes via temporary zoom in the disposable native test, restoring original zoom before remaining checks. No change to native UI, source, release HTML or checkpoint; independent integrity, strict browser fingerprint, real macOS Electron and packaged signed DMG proofs are pending on the correction commit. Inspect actual HEAD/runs, no automatic retries, retain physical Mac review as separate.

## 2026-12-03 — A2 single-row native header test corrected and fully verified in native CI

Exact tested A2 code commit `dd20a16fe11ae528e36568e04c6ee1cd3ae2a624`: checkpoint integrity `47195853094` PASS, native Electron `47195853028` PASS (job `144574290202`, macOS 27.0.1 ARM64), strict protected browser fingerprint reuse gate `144573941479` PASS from original full run `46771380121`; signed native package `47195852970` PASS (job `144575272366`, real packaged GUI smoke). Previous wide-label test failure on small hosted Mac resolved by checking actual CSS viewport, exercising both width modes under temporary zoom and restoring zoom; test only, canonical source/build/asset/checkpoint unchanged. Verified temporary DMG GitHub artifact `15771180136` (expires 2026-12-17 20:30 UTC): `Gallery-A2-Local-Test-0.0.0-test.1-arm64.dmg`, **121,517,340** bytes, SHA-256 `1aec0582c50f6e2a875748ccd56a25e8f9396661c56626d619b4ae97a9df2396`, ad-hoc signed/not notarized/not an official release. Detailed job IDs and preservation evidence in DEVELOPMENT-STATE.md. **Only pending:** user's own Mac visual acceptance. The evidence documentation commit needs independent integrity PASS but must not trigger a new full browser/native package.

## 2026-12-03 — A2 rapid-shrink native surface experiment (CI and visual review pending)

User's Mac recording: bright white afterimage ONLY on fast native window shrinking, trailing right/bottom, while Gallery HTML reflows correctly. User approved trying **A2-only native fix**, not Gallery CSS. Reversible Electron `BrowserWindow` native backing `#0a1014` matches the shared six-theme `--desktop`, with shadow invalidation only during actual shrinking and at manual drag end (bounded to ~32ms); no change on grow/Fill/fullscreen. New focused host mock and real Mac smoke assertions, preserved read-only security, all existing tests. Prior verified Mac A2 prototype code `dd20a16fe11ae528e36568e04c6ee1cd3ae2a624`, DMG artifact `15771180136`, sha256 `1aec0582c50f6e2a875748ccd56a25e8f9396661c56626d619b4ae97a9df2396`. New exact candidate CI and physical visual test pending; do not claim artifact fixed or release. Check GitHub HEAD/native Electron/DMG runs before actions, protect original Gallery source/checkpoint/publisher.

## 2026-12-04 — A2 shrink-only native surface experiment CI passed; Mac visual review pending

Exact A2 code commit `05ee681060b8f76b24afd582b7d9af009d4767bd`: checkpoint integrity `47221857730` PASS; browser fingerprint gate reused untouched nine-shard proof `46771380121` (native gate job `144666169026` PASS); real macOS 27 ARM64 Electron `47221857825` job `144666419648` PASS; native signed DMG `47221857819` job `144666900685` PASS, including packaged GUI and read-only database smoke. New test DMG artifact `15783420830`, inner 121,523,633 bytes, SHA-256 `a299754e1e4d6e7fe25e503db7c8ae578acc58e1d3782590362ad2b45d18d072`, expires 2026-12-17 23:07 UTC. Only experimental native background/shrink-shadow refresh, no canonical source/build/assets/checkpoint changes. **Actual transient white trailing artifact remains unverified until user physically shrinks right, bottom and corner on Mac**. Never claim fixed based on CI alone. Existing previous tested A2 baseline remains pinned at `dd20a16fe11ae528e36568e04c6ee1cd3ae2a624`. This documentation-only handoff update requires its independent integrity check; do not restart native workflows or trigger publisher.

## 2026-12-04 — User confirms A2 rapid-shrink white artifact FIXED

User tested temporary native A2 candidate code `05ee681060b8f76b24afd582b7d9af009d4767bd`, packaged DMG artifact `15783420830`, and explicitly confirmed **“that fixed it.”** The rapid-shrink right/bottom white afterimage is **physically accepted as resolved on the user's Mac**, beyond the previous exact native/packaged CI PASS. Preserve BOTH native host changes (dark opaque `#0a1014` backing plus shrink-only shadow invalidation) and related tests; exact individual causal contribution unproven. Do not infer the rest of the A2 UI prototype has been approved. Release HTML, source, assets and immutable checkpoint unchanged; no new build required for this docs-only acceptance record. Check GitHub latest HEAD and independent integrity result on documentation commit; resume other approved Mac visual refinements only when requested.

## 2026-12-05 — Gallery appearance prototype (pending GitHub proof)

Approved new source-only *detached worktree* request `gallery/changes/previews/2026-12-05-appearance-mode-tint-preview-01.py` on parent `a98e5356b35ad9d6f899839589e7d337bc3a7dc1`: Dark, Light, System; independent Mint, Blue, Rose, Amber, Graphite tint selections; Dark/Mint defaults; subtle accent-colored surfaces. Exact anticipated lightweight HTML 674035 bytes SHA-256 `7f8bca7ebe2a64b4b64a2c7c8f49c321633a1dea651b26c9709ab1a2695afcff`. One approval heading + preview-only scope marker in `APPROVED-DECISIONS.md`. This is not a canonical theme migration or Mac build; original six themes, tracked HTML, checkpoint and accepted A2 host fixes remain unmodified. Inspect actual HEAD and fast preview/integrity runs; if both PASS, supply the artifact for visual review. Never claim fully verified release or native light-mode support.

## 2026-12-05 — Appearance experiment verified (user visual approval pending)

Approved isolated appearance request exact commit [`53eef36312ad40847e725b382d3aac8eb1812ee1`](https://github.com/zonetrooper90/StrawVerse-mac/commit/53eef36312ad40847e725b382d3aac8eb1812ee1), dedicated preview run `47540539503` job `145737577920` PASS; independent integrity run `47540539465` job `145737577845` PASS. Extracted standalone HTML: 674,035 bytes, SHA-256 `7f8bca7ebe2a64b4b64a2c7c8f49c321633a1dea651b26c9709ab1a2695afcff`; GitHub artifact `15940708695` (expires Dec 12 16:12 UTC). Local Chromium checks of Dark/Light/System, five tints, selected state, reduced motion and error-free Settings PASS. **This is not a verified full release and not a Mac build**; physical appearance/contrast review is next. Both published HTML Git blobs, six canonical themes and src, checkpoint and accepted Mac native window remain unchanged. No publisher/browser/native work was restarted or requested. The documentation-only closure commit needs independent integrity verification.

## 2026-12-05 — Stronger Light-mode tint experiment requested (verification pending)

Following user feedback that Light mode appeared almost neutral, new approved nonreleased source-only preview request `gallery/changes/previews/2026-12-05-appearance-mode-tint-preview-02.py`. User requests more apparent color on navigation, card and selected surfaces while retaining neutral workspace and **identical Dark mode**. Exact expected lightweight output: 676,578 bytes, SHA-256 `ac7d90c3f8c7a55f79f687e89de27feb09dcb13c0c10f3956444674607948977`, source patch CSS final blob `b8ecd7960b9a162533f09e8f1cf4361bdbbc831e` and unchanged original preview JS blob `c3736066d4197bcb556026635d2d0a5f2ef6f606`. Original code and builds/pointer/Mac A2 fix preserved. Inspect dedicated preview run/artifact and independent integrity result on exact request commit, then offer standalone HTML for user visual review; not a full release.

## 2026-12-05 — Stronger Light prototype ready for user's visual review

Light-only revision 02 request [`a1e55fa703d4e557ea0a41dc20a6951ef1ec8259`](https://github.com/zonetrooper90/StrawVerse-mac/commit/a1e55fa703d4e557ea0a41dc20a6951ef1ec8259), dedicated preview `47541644036` job `145741000753` PASS; original integrity `47541644065` job `145741000504` PASS. GitHub ZIP artifact `15942565215`, expires 2026-12-12 16:23 UTC. Inner standalone HTML **676578 bytes**, SHA256 `ac7d90c3f8c7a55f79f687e89de27feb09dcb13c0c10f3956444674607948977`, locally verified and Chromium interactive tested. New Light mode: visibly stronger tinted header/nav/Settings sidebar/cards, neutral workspace; Dark mode byte-identical to v1. User visual review needed; no full release or Mac app build and canonical six-theme/source/HTML/checkpoint/A2 fixes unchanged. Docs-only closure needs exact-commit integrity PASS.

## 2026-12-05 — Light appearance continuity v3 approved, CI pending

User-provided screenshot of v2 shows header tinted substantially more than the neutral Discover body; Dark mode has no reported issue. New separately approved isolated preview `gallery/changes/previews/2026-12-05-appearance-mode-tint-preview-03.py`, exact previous v2 source patch + 1195-byte Light CSS only, to synchronize main surface and header across Mint/Blue/Rose/Amber/Graphite. Dark styling identical. Expected standalone HTML **677773 bytes**, SHA-256 `bdef84e0032a4a08dbf4514accc911bc057426064fcfb9c5733d40010c6d8891`; source CSS blob `9cf323c6ec9d14403c9a67841cf5dbf91f26957b`, JS blob `c3736066d4197bcb556026635d2d0a5f2ef6f606`. Must verify exact new preview/integrity workflow results and GitHub artifact before user testing. No release, no native Mac build and no changes to published HTML, canonical src, checkpoint or accepted A2 native fix.
## 2026-12-05 — Light appearance continuity v3 VERIFIED; user visual acceptance pending

Isolated request code SHA `0ae9f11e5887b60bdbd9610d30f6e6a4327d135d`. Preview [run 47542495810](https://github.com/zonetrooper90/StrawVerse-mac/actions/runs/47542495810), job `145743682627`, PASS; independent integrity [run 47542495839](https://github.com/zonetrooper90/StrawVerse-mac/actions/runs/47542495839) job `145743682485`, PASS. Artifact `15942341900` expires 2026-12-12 16:31:47 UTC; extracted standalone Gallery HTML **677773 bytes**, SHA-256 `bdef84e0032a4a08dbf4514accc911bc057426064fcfb9c5733d40010c6d8891`. Exact source patch v2 + 1195-byte Light-only continuity correction, Dark unchanged, main page surface now shares header's tint across all five tints. Original canonical source, both tracked HTML builds, checkpoint, and accepted Electron A2 host are untouched. User visual review needed; not a full release or Mac app. The closure docs-only commit requires exact-commit integrity verification, no browser/publisher/native reruns.

## 2026-12-05 — Stronger Light canvas 28% isolated experiment (GitHub check pending)

User says cohesive v3 is better but too subtle. Approved temporary v4 script `gallery/changes/previews/2026-12-05-appearance-mode-tint-preview-04.py` restores v3 verified patch then applies 635-byte Light-only CSS: canvas 28% accent, header 26–30%, reduced radial tint, Dark styling byte-identical. Expected artifact lightweight HTML **678408 bytes**, SHA-256 `2aed446d1a86197c9a44333219a4a873fb537674840596a4ee8ce1fb182d3980`; temporary CSS blob `c9210ad71e36e6e707017d72f3537f0b930c3e86`, JS `c3736066d4197bcb556026635d2d0a5f2ef6f606`. Check exact active branch, dedicated preview + checkpoint integrity run IDs and outcomes, then deliver tested standalone artifact for user visual review. Canonical full and light HTML, original six themes, source, assets, pointer and accepted A2 native host unchanged. Not a full release.
