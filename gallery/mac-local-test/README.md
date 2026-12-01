# Gallery A2 temporary Mac test — native ad-hoc-signed DMG

**Development-only local test. Not the released Gallery, not StrawVerse,
not Apple-notarized, and not a fully verified Gallery milestone.**

The previous Linux-cross-packaged, **unsigned ZIP was rejected by the user's
Mac** with a "damaged and can't be opened" warning. Its archive CRC was valid
but it had no code-signature seal. **Do not distribute or recommend that old
ZIP again.** A code-signature/Gatekeeper incompatibility is the leading
hypothesis, but no macOS security-assessment logs were collected and the exact
reason is not conclusively known.

The replacement deliberately reuses the already **proven repository
macOS 27 Electron Builder** path from gallery-macos-offline-diagnostic.yml:
assemble the strictly allowlisted Gallery A2 application, build an Apple
Silicon DMG using Electron Builder 26.15.3 and Electron 42.5.0, apply an
**ad-hoc macOS code signature**, verify that signature, verify and mount the
DMG, verify the signature inside the mounted image, and execute the *packaged
Mac GUI* on the real GitHub macOS 27 ARM64 runner. The GUI itself reports a
read-only Gallery-owned empty-database snapshot check, security boundary,
absence of fictional demo entries and embedded-HTML reload. Upload only if
these Mac checks all pass, with exact commit, SHA-256, byte count and a
test-only provenance document.

**Ad-hoc signing is not Developer ID signing or Apple notarization.** macOS
Gatekeeper may still require individual manual Open approval. Even if these
checks pass on GitHub, the user's actual Mac must also open the app before
local acceptance. Never describe a Linux-built unsigned artifact or
a macOS 26 advisory test as a verified macOS 27 release.

## Separation and data safety

- Test-app display name: Gallery A2 Local Test
- Separate bundle ID: dev.gallery.a2-local-test
- Own macOS Application Support folder: Gallery-A2-Local-Test
- Empty Gallery-owned SQLite schema only (no StrawVerse DB discovery or import)
- Existing bounded read-only gallery.snapshot.v1 IPC, exact trusted renderer
  frame, sandbox, context isolation and blocked network/navigation/permissions
- No provider extensions, streaming, MPV, downloads, backend server,
  user-visible data writes, external assets or runtime Python
- Routine source-first HTML changes continue in the **unpackaged** A2
  development shell. Cmd+R in the Mac test DMG merely reloads its embedded
  committed HTML; it cannot fetch updated code.

No change to the original Gallery full/lightweight HTML, approved source
or animations, artwork/assets, immutable checkpoint, production Mac app or
native release verification workflows.

## Download and local user acceptance — only after the native CI passes

Open the successful GitHub Actions run called
"Gallery A2 temporary native macOS ad-hoc-signed DMG", and select
"Gallery-A2-Local-Test-ADHOC-SIGNED-DMG" in the Artifacts section.
Extract GitHub's wrapper ZIP to get the DMG. Open the DMG, and launch the
test app. It should show an empty local Gallery Library, allow navigation,
and reload its frozen interface with Cmd+R. There is deliberately no
StrawVerse library import.

A properly ad-hoc-signed Mac app may still prompt macOS Security & Privacy
for approval because it is not notarized; use only the normal system controls
where available. If macOS says it is damaged or refuses to open, stop and
report the precise warning. **Do not disable Gatekeeper globally, clear
quarantine in Terminal, or force bypass a security rejection.**

Note: macOS GitHub-hosted runners were not allocating for the original A2
xcode-27 and macos-26 jobs; both canceled after approximately 15 minutes
without starting. The new native workflow may encounter the same external
capacity problem. **If a runner is never allocated, no DMG is delivered.**
A runner-allocation failure is not an application test result and must not
trigger an unbounded retry or another Linux unsigned fallback.

## Verification chain

- Ubuntu source/checkpoint validation, exact package allowlist, isolated
  renderer build and existing IPC/host security tests
- macOS 27 ARM64 native packaging and actual Mach-O executable check
- Electron Builder ad-hoc codesign, strict/deep code-seal validation
- macOS hdiutil verification, mounted DMG bundle signature and unique app ID
- *Packaged* Electron GUI test; renderer must report ready with empty
  Gallery-owned Library and visible History, no demo seeds, only the bounded
  read-only IPC bridge, no renderer Node, and working embedded HTML reload
  without changing the Gallery-owned SQLite database
- Archive checksum + exact-commit build provenance; artifact only on success
- No user-installed app acceptance or official milestone until the user
  actually opens and confirms it; full release still needs existing
  exact-commit dual-HTML/checkpoint/independent workflow safeguards.


## 2026-12-01 — Approved option 1 native integrated window test (pending verification)

The user approved a macOS-native **integrated** Gallery A2 test window, not a transparent/frameless shell. It uses Electron `titleBarStyle:'hiddenInset'`, native traffic lights, an A2-only full-viewport document with no separate HTML desktop/background gutters, draggable header whitespace and no-drag buttons/tabs/search; macOS owns external floating-window rounding. Inner HTML is square in normal/Fill/tile/fullscreen so there cannot be **additional CSS corner gaps**. Full Screen is distinct from Fill; the true fullscreen transition removes the traffic-light logo inset, restored afterward. An OS-defined corner mask or tiling margins may still require real-device visual acceptance. No changes were made to canonical Gallery's full/lightweight releases, source/artwork/assets, or snapshot IPC.

A preliminary GitHub candidate `a08f64d700e3a0dfae397b1188d1678ba7df73e2` had a **deterministic test-only false failure**: the new host unit test expected single quotes around the injected native-state string, but the code deliberately JSON-stringifies double quotes. Ubuntu jobs `142671433799` in run `46655701299` and `142671433519` in run `46655701338` failed at that exact assertion; Mac package and standalone Mac jobs were skipped. Those runs were **not** retried. The follow-up corrects only the test string expectation and records scope, then must pass the fresh native+original security/checkpoint browser gates before a new user-test DMG can be delivered. The previous working DMG remains available.


### 2026-12-01 — Real macOS packaged test first Fill/restore diagnosis

Native Mac package run `46655928599`, job `142672556270`, passed the actual codesigned/mounted bundle verification and entered real packaged UI smoke. It **failed** after exercising `win.maximize()` and `win.unmaximize()` because `data-gallery-native-window-mode` stayed `fill` (the reporter measured a full-bleed 1024×677 renderer) for 12 seconds. The runner's available display was smaller than Gallery's default 1260×830 initial window. On macOS, zoom/unzoom state depends on an actual previously smaller window; Electron's native macOS implementation documents special zoom/unzoom edge cases. Do not retry that completed failure. A new exact-commit candidate establishes an explicit 820×550 nonmaximized test window first, then requires maximize, unmaximize with matching original bounds, true macOS Full Screen entry/exit, and Cmd+R—all on the actual **packaged** app. Native macOS corner clipping and user physical Mac acceptance remain unverified until the actual corrected package passes and the user checks it.

### 2026-12-01 — Native Fill/restore test correction: create a floating frame first

The second real native Mac package candidate `2825ea5374a6d7aa004c0998db93c533af5c2d68` passed the unchanged browser matrix `46656712265` and checkpoint integrity `46656712235`, but failed package run `46656712392` / macOS 27 job `142675350454` during the same post-Fill restore check. The native window still reported `fill` at 1024x677 after `unmaximize()`, even after `setBounds(820x550)` was called on the window *after* initial construction. The ad-hoc-signed DMG and mounted code-signature checks passed; no artifact was distributed.

The new narrow test correction makes the packaged CI-only window **start life** with a native 820x550 floating frame *at BrowserWindow construction*, eliminating the prior oversized 1260x830-to-small-window resize on the constrained hosted display. A normal Gallery A2 launch retains exactly the original 1260x830 default. The native packaged smoke must still independently establish nonmaximized floating bounds, really enter Fill, exit Fill back to the original bounds within 5 px, enter/exit true Full Screen, preserve full-bleed UI/no corner cutouts, and reload with unchanged read-only SQLite data. The test MUST fail if macOS refuses real Fill/restore; no synthetic state, skip, retry or bounds reset is permitted. The failure reporter now includes actual native bounds/maximized/fullscreen state. Add explicit normal/test-window source and packaged-stage assertions; no changes to canonical Gallery HTML/source, assets, checkpoint, IPC permissions, original browser workflow or release processes. User-local visual acceptance remains pending until all real native checks pass.

