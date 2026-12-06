#!/usr/bin/env python3
"""Stage a separate temporary Apple Silicon Gallery A2 test app from GitHub source.

Must run on a disposable checkout, with a staged output directory OUTSIDE
the repository. Never edit or deliver canonical Gallery HTML or modular source.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GALLERY = HERE.parent
REPO = GALLERY.parent
SNAPSHOT_SOURCE = GALLERY / "integration"
STANDALONE = GALLERY / "standalone-mac"
FILE_MAP = {
    HERE / "main.cjs": "standalone-mac/main.cjs",
    STANDALONE / "host.cjs": "standalone-mac/host.cjs",
    STANDALONE / "preload.cjs": "standalone-mac/preload.cjs",
    SNAPSHOT_SOURCE / "gallery-store.cjs": "integration/gallery-store.cjs",
    SNAPSHOT_SOURCE / "snapshot.cjs": "integration/snapshot.cjs",
}
APP_NAME = "Gallery A2 Local Test"
APP_ID = "dev.gallery.a2-local-test"
ELECTRON = "42.5.0"



def replace_exact(text, before, after):
    """Fail closed if approved A2-only staging anchor changes."""
    if text.count(before) != 1:
        raise ValueError("Unexpected isolated Mac staging source anchor")
    return text.replace(before, after, 1)


def apply_packaged_appearance_overlay(app: Path):
    """Apply narrowly scoped native appearance plumbing ONLY to staged copies.

    Renderer appearance comes from the pinned user-approved Rev06 worktree patch.
    Gallery's canonical HTML, CSS, JS and original Electron host stay untouched.
    """
    preload = app / "standalone-mac/preload.cjs"
    src = preload.read_text(encoding="utf-8")
    src = replace_exact(src, "  readSnapshot: request => ipcRenderer.invoke('gallery:standalone:snapshot:v1', request),\n}));",
        "  readSnapshot: request => ipcRenderer.invoke('gallery:standalone:snapshot:v1', request),\n}));")
    src += """
// Packaged A2 appearance prototype only. No public renderer IPC, network or
// filesystem permission; the sandboxed preload observes two local attributes.
const GALLERY_APPEARANCE_CHANNEL='gallery:standalone:appearance:v1';
window.addEventListener('DOMContentLoaded',()=>{
 const body=document.body;
 const report=()=>{
  const mode=body?.dataset.galleryMode, tint=body?.dataset.galleryTint;
  if((mode==='dark'||mode==='light')&&
     ['mint','blue','rose','amber','graphite'].includes(tint)){
   ipcRenderer.send(GALLERY_APPEARANCE_CHANNEL,{mode,tint});
  }
 };
 report();
 new MutationObserver(report).observe(body,{
  attributes:true,attributeFilter:['data-gallery-mode','data-gallery-tint']
 });
});
"""
    preload.write_text(src, encoding="utf-8")

    host = app / "standalone-mac/host.cjs"
    src = host.read_text(encoding="utf-8")
    anchor = "const NATIVE_DESKTOP_BACKGROUND = '#0a1014';"
    addition = """const GALLERY_APPEARANCE_CHANNEL='gallery:standalone:appearance:v1';
const LIGHT_TINTS=Object.freeze({
 mint:'#397b62', blue:'#416987', rose:'#975568',
 amber:'#805b29', graphite:'#555d65'
});
// Exactly the user-approved 72% neutral / 28% Light tint canvas mixture.
function lightNativeBacking(tint){
 const accent=LIGHT_TINTS[tint], base='#eff4f1';
 if(!accent)return null;
 const channel=n=>Math.round(parseInt(base.slice(n,n+2),16)*.72+
  parseInt(accent.slice(n,n+2),16)*.28).toString(16).padStart(2,'0');
 return '#'+channel(1)+channel(3)+channel(5);
}
"""
    src = replace_exact(src, anchor, anchor + "\n" + addition)
    before = "  ipcMain.handle(IPC_CHANNEL, handler);"
    replacement = """  // A2 packaged test appearance only: main-frame and trusted-file authorized,
  // exact two-key enum payload. No arbitrary renderer color, data or path.
  const appearanceHandler=(event,request)=>{
    if(!alive || event?.sender!==contents ||
       !event.senderFrame || event.senderFrame!==contents.mainFrame ||
       event.senderFrame.url!==trustedUrl || !request ||
       typeof request!=='object' || Array.isArray(request) ||
       Object.keys(request).sort().join(',')!=='mode,tint' ||
       !['dark','light'].includes(request.mode) ||
       !Object.hasOwn(LIGHT_TINTS,request.tint))return;
    const color=request.mode==='dark'?NATIVE_DESKTOP_BACKGROUND:
      lightNativeBacking(request.tint);
    if(color && !win.isDestroyed())win.setBackgroundColor(color);
  };
  ipcMain.on(GALLERY_APPEARANCE_CHANNEL,appearanceHandler);
  ipcMain.handle(IPC_CHANNEL, handler);"""
    src = replace_exact(src, before, replacement)
    src = replace_exact(src,
        "    ipcMain.removeHandler(IPC_CHANNEL);\n",
        "    ipcMain.removeHandler(IPC_CHANNEL);\n"
        "    ipcMain.removeListener(GALLERY_APPEARANCE_CHANNEL,appearanceHandler);\n")
    host.write_text(src, encoding="utf-8")

    main = app / "standalone-mac/main.cjs"
    src = main.read_text(encoding="utf-8")
    anchor = "    // Confirm stable search-field geometry across a real open/close in the"
    check = """    // REAL packaged native appearance verification. The existing 70px
    // centered header, real traffic lights and read-only bridge stay intact.
    const appearance=async()=>host.win.webContents.executeJavaScript(
      '({mode:document.body.dataset.galleryMode,'+
      'tint:document.body.dataset.galleryTint,'+
      'preview:document.body.dataset.galleryPreview,'+
      'header:document.querySelector(".top").getBoundingClientRect().height})');
    const beforeAppearance=await appearance();
    if(beforeAppearance.preview!=='on' || beforeAppearance.mode!=='dark' ||
       beforeAppearance.tint!=='mint' ||
       Math.abs(beforeAppearance.header-70)>1 ||
       host.win.getBackgroundColor().toLowerCase()!=='#0a1014')
      throw new Error('PACKAGED_A2_REV06_DARK_NATIVE_APPEARANCE_MISSING_'+
        JSON.stringify(beforeAppearance));
    await host.win.webContents.executeJavaScript(
      '(()=>{document.getElementById("settings").click();'+
      'document.querySelector("[data-gallery-mode=light]").click();'+
      'document.querySelector("[data-gallery-tint=rose]").click();})()');
    let afterAppearance=await appearance();
    const untilAppearance=Date.now()+5000;
    while(host.win.getBackgroundColor().toLowerCase()==='#0a1014' &&
          Date.now()<untilAppearance)await new Promise(resolve=>setTimeout(resolve,70));
    const nativeLight=host.win.getBackgroundColor().toLowerCase();
    if(afterAppearance.mode!=='light'||afterAppearance.tint!=='rose'||
       nativeLight==='#0a1014'||Math.abs(afterAppearance.header-70)>1)
      throw new Error('PACKAGED_A2_REV06_LIGHT_NATIVE_BACKING_MISSING_'+
        JSON.stringify({afterAppearance,nativeLight}));
    await host.win.webContents.executeJavaScript(
      '(()=>{document.querySelector("[data-gallery-mode=dark]").click();'+
      'document.querySelector("[data-gallery-tint=mint]").click();'+
      'document.getElementById("settings").click();})()');
    const untilDark=Date.now()+5000;
    while(host.win.getBackgroundColor().toLowerCase()!=='#0a1014' &&
          Date.now()<untilDark)await new Promise(resolve=>setTimeout(resolve,70));
    if(host.win.getBackgroundColor().toLowerCase()!=='#0a1014')
      throw new Error('PACKAGED_A2_REV06_DARK_BACKING_NOT_RESTORED');
"""
    src = replace_exact(src, anchor, check + "    // Confirm stable search-field geometry across a real open/close in the")
    main.write_text(src, encoding="utf-8")


def sha256(file: Path):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def stage(root: Path):
    root = root.resolve()
    # Do not place staging output in the source checkout or overwrite any
    # tracked Gallery artifacts. The caller must pass a disposable directory.
    if root == REPO.resolve() or root.is_relative_to(REPO.resolve()):
        raise ValueError("Staging output must be outside the repository")
    if root.exists():
        if not root.is_dir() or any(root.iterdir()):
            raise ValueError("Staging output must be a new empty directory")
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [sys.executable, str(GALLERY / "tools/build-gallery.py"), "--check"],
        cwd=REPO, check=True,
    )
    app = root / "app"
    app.mkdir()
    for source, rel in FILE_MAP.items():
        dest = app / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    html = app / "standalone-mac/Gallery-A2-Test.html"
    subprocess.run(
        [sys.executable, str(STANDALONE / "build-ui.py"),
         "--output", str(html), "--mode", "full", "--appearance-preview"],
        cwd=REPO, check=True,
    )
    apply_packaged_appearance_overlay(app)
    content = html.read_bytes()
    if b"gallery.previewAppearance.mode" not in content or b"data-gallery-tint" not in content:
        raise ValueError("Pinned Rev06 appearance is missing from packaged renderer")
    # Fail closed if isolated live-data adaptation is missing or it still
    # contains known fictional demo library records.
    for expected in [b"const demo=[];", b"window.galleryStandalone.readSnapshot",
                     b"Gallery A2", b"const SOURCE_PREVIEW_LISTINGS=Object.freeze({});"]:
        if expected not in content:
            raise ValueError("Live-data interface isolation failed")
    # Metadata functions retain historic design references even when their
    # fictional catalogue is absent. Only reject actual seeded model records.
    if b"const demo=[{id:'demo:quints'" in content or b"const whSeed=[{" in content:
        raise ValueError("Fictional Gallery demo records leaked into native test")

    # Use exactly the proven native Mac electron-builder/ad-hoc DMG route.
    # Do NOT install a backend, provider, StrawVerse package, or native addon.
    runtime_files = [
        "standalone-mac/main.cjs",
        "standalone-mac/host.cjs",
        "standalone-mac/preload.cjs",
        "standalone-mac/Gallery-A2-Test.html",
        "integration/gallery-store.cjs",
        "integration/snapshot.cjs",
        "package.json",
    ]
    if len(set(runtime_files)) != 7:
        raise ValueError("Duplicate packaged A2 runtime file")
    package = {
        "name": "gallery-a2-local-test",
        "version": "0.0.0-test.1",
        "private": True,
        "description": "Unreleased isolated Apple Silicon A2 Gallery test",
        "main": "standalone-mac/main.cjs",
        "scripts": {
            "package:mac": "electron-builder --mac dmg --arm64 --publish never",
        },
        "devDependencies": {
            "electron": ELECTRON,
            "electron-builder": "26.15.3",
        },
        "build": {
            "appId": APP_ID,
            "productName": APP_NAME,
            "asar": True,
            "npmRebuild": False,
            "electronVersion": ELECTRON,
            "files": runtime_files,
            "mac": {
                "target": ["dmg"],
                "identity": "-",
                "hardenedRuntime": True,
                "category": "public.app-category.utilities",
                "artifactName": "Gallery-A2-Local-Test-${version}-${arch}.${ext}",
            },
        },
    }
    (app / "package.json").write_text(json.dumps(package, indent=2) + "\n", encoding="utf-8")
    sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
    ).strip()
    provenance = {
        "kind": "GALLERY_A2_LOCAL_TEST_NOT_RELEASE",
        "source_commit": sha,
        "bundle_id": APP_ID,
        "product_name": APP_NAME,
        "target": "darwin-arm64",
        "electron": ELECTRON,
        "renderer_contract": "gallery.snapshot.v1",
        "appearance": "accepted-revision-06-provisional-native-layout",
        "native_light_backing": "trusted-enum-main-frame-only",
        "renderer_html_bytes": len(content),
        "renderer_html_sha256": sha256(html),
        "canonical_release_unchanged": True,
        "macos_verified": False,
        "signed_or_notarized": False,
        "only_gallery_owned_data": True,
    }
    (root / "PROVENANCE.json").write_text(json.dumps(provenance, indent=2) + "\n")
    subprocess.run(
        [sys.executable, str(GALLERY / "tools/build-gallery.py"), "--check"],
        cwd=REPO, check=True,
    )
    print(json.dumps(provenance, sort_keys=True))
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stage(args.out)


if __name__ == "__main__":
    main()
