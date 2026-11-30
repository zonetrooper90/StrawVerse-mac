# Gallery A2 temporary local Mac test (not a release)

This is the narrow Apple Silicon fallback when GitHub's hosted macOS 27 and
macOS 26 runners cannot allocate a machine. It uses a Linux CI runner to
cross-package the **existing approved A2 Electron shell and Gallery interface**
as a self-contained macOS .app. The .app does not run or import StrawVerse and
does not contact streaming providers or download media.

The bundle is **unsigned and not notarized**, and Linux cannot launch it as a
real Mac app. GitHub CI verifies its sources, structure, architecture,
executable, renderer checksums and compressed archive. **A macOS user must
still validate opening, navigation and reload locally.** Even after that
user test the project's mandatory macOS 27 GitHub workflows are not waived,
and this is not a full verified milestone or distribution channel.

The bundle identifier is **dev.gallery.a2-local-test**, visibly named
"Gallery A2 Local Test". It uses only an independent Gallery-owned
Gallery-A2-Local-Test/gallery.sqlite directory under the user's macOS
Application Support. Initial Library/Watch History are intentionally empty;
this does not import a StrawVerse database. The test only exposes a
read-only Gallery-owned data snapshot through exact-main-frame IPC, with
no renderer write command, no network requests and no providers/MPV.

## How to get the test app

Once the Linux workflow has **successfully completed**, open the Actions run
for "Gallery A2 temporary Apple Silicon test package" and select the artifact
named Gallery-A2-Local-Test-arm64-UNSIGNED. GitHub downloads an outer artifact
ZIP containing Gallery-A2-Local-Test-arm64.zip and two small evidence files.
Extract the outer ZIP and then the inner app ZIP, which preserves the macOS
.app bundle's executable permissions and framework symlinks.

There is currently no safe one-click signed DMG delivery without a working
Mac build/notarization path. This extra ZIP extraction is a temporary
infrastructure workaround, not the intended Gallery delivery experience.

On the Mac, double-click Gallery A2 Local Test.app. macOS Gatekeeper may
block it because it is unsigned; if the user's Mac permits a one-time
exception, the supported UI path is to try opening the app, then visit
**System Settings -> Privacy & Security -> Open Anyway** and confirm the
exception for this exact downloaded test app. Do **not** disable Gatekeeper
globally and do **not** run commands to bypass the system's security checks.
If it remains blocked or says it is damaged, stop and report that result.

To test: ensure the app opens its Library, shows no fabricated entries,
navigate between Library / Watch History / Discover, press Cmd+R (reload
the EMBEDDED interface, not source-rebuild), and quit/reopen. The app does
not yet acquire titles, stream, download or import a StrawVerse library.
Please report your actual macOS version and any error wording/screenshots
if the test fails.

**Source changes** still use the separate A2 DEVELOPMENT Electron shell and
its fast source-reload mechanism. The temporary bundled test app has a frozen
interface from one exact commit; updating that packaged app requires a new
package, not an inline update.

## Implementation and verification

- Stage from a disposable checkout:
  python3 gallery/mac-local-test/stage-package.py --out /tmp/gallery-a2-package-stage
- Run structural tests: python3 gallery/mac-local-test/test_stage.py
- Check host tests: node --test gallery/standalone-mac/host.test.cjs
- The dedicated Ubuntu workflow packages Electron 42.5.0 darwin-arm64
  using @electron/packager 19.0.5 and a distinct test bundle identifier.
- The archived zip uses zip -y to preserve symlinks, verifies with unzip,
  checks Info.plist and Mach-O architecture, and records SHA-256/provenance.
- No repository HTML/source, assets, checkpoint, main app, original A2/macOS
  workflows or native StrawVerse files are changed by the staging process.
- Avoid any claim of Mac executable verification from Linux structural checks.
