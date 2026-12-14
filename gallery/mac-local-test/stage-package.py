#!/usr/bin/env python3
"""Stage a separate temporary Apple Silicon Gallery A2 test app from GitHub source.

Must run on a disposable checkout, with a staged output directory OUTSIDE
the repository. Never edit or deliver canonical Gallery HTML or modular source.
"""
import argparse
import hashlib
import json
import re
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
# Synthetic 2s baseline-profile H.264 fixture, kept ONLY in A2 tests.
CI_H264_MP4 = HERE / "fixtures/h264-baseline-2s.mp4"
CI_H264_SHA256 = "9ed44bde70f5634df1d276537213d9727097b1c31ec0f4900debd7dec473f3b7"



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


LOCAL_PLAYBACK_MODULE = (HERE / "local-playback.cjs").read_text(encoding="utf-8")


def prefill_native_navigation(html: Path):
    """Populate native A2 nav from the exact canonical icon definitions before paint.

    The canonical template has empty nav buttons until bootstrap JS runs; on
    reload Chromium can briefly paint the selected pill without its foreground.
    This is a staged-only render correction, not a canonical theme/design edit.
    """
    raw = html.read_text(encoding="utf-8")
    bootstrap = (GALLERY / "src/js/19h-bootstrap.js").read_text(encoding="utf-8")
    labels = {"discover": "Discover", "library": "Library", "downloads": "Downloads"}
    for name, title in labels.items():
        match = re.search(r"\b" + name + r":'(<svg[^']*</svg>)'", bootstrap)
        if not match:
            raise ValueError("Missing canonical A2 navigation icon: " + name)
        selected = ' active' if name == 'discover' else ''
        aria = ' aria-current="page"' if name == 'discover' else ''
        opener = (f'<button type="button" class="tab{selected}" id="nav-{name}"'
                  f' data-view="{name}"{aria}>')
        raw = replace_exact(raw, opener + "</button>",
            opener + '<span class="tab-label-wrap">' + match.group(1) +
            '<span>' + title + '</span></span></button>')
    init = ("for(const name of ['discover','library','downloads'])"
        "document.getElementById('nav-'+name).innerHTML=`"
        '<span class="tab-label-wrap">${galleryNavSvg[name]}'
        '<span>${name[0].toUpperCase()+name.slice(1)}</span></span>`;')
    guarded = ("for(const name of ['discover','library','downloads']){"
        "const tab=document.getElementById('nav-'+name);"
        "if(!tab.querySelector('.tab-label-wrap'))tab.innerHTML=`"
        '<span class="tab-label-wrap">${galleryNavSvg[name]}'
        '<span>${name[0].toUpperCase()+name.slice(1)}</span></span>`;')
    guarded += "}"
    raw = replace_exact(raw, init, guarded)
    html.write_text(raw, encoding="utf-8")


def install_local_player_stage(app: Path):
    """Build the first tightly scoped user-selected local-media prototype.

    Staged A2-only overlay: no edits to generated HTML or canonical source.
    Only a user-picked video is served through a token-guarded loopback URL.
    """
    # Only loopback is allowed as a media source in disposable A2.
    # No public network permission or canonical HTML change.
    html = app / "standalone-mac/Gallery-A2-Test.html"
    raw = html.read_text(encoding="utf-8")
    raw = replace_exact(raw, "media-src file: blob:; connect-src 'none'",
                        "media-src file: blob: http://127.0.0.1:*; connect-src 'none'")
    html.write_text(raw, encoding="utf-8")
    module = app / "standalone-mac/local-playback.cjs"
    module.write_text(LOCAL_PLAYBACK_MODULE, encoding="utf-8")
    main = app / "standalone-mac/main.cjs"
    text = main.read_text(encoding="utf-8")
    text = replace_exact(text, "const { app, Menu, dialog } = require('electron');",
        "const { app, Menu, dialog } = require('electron');\n"
        "const localPlayback = require('./local-playback.cjs');")
    text = replace_exact(text, "app.enableSandbox();",
        "app.enableSandbox();\n"
        "// A2 packaged profile must exist BEFORE privileged scheme/session startup.\n"
        "// Otherwise Electron initializes native caches under the default\n"
        "// Application Support directory instead of isolated Gallery userData.\n"
        "const galleryEarlyUserData = path.join(app.getPath('appData'), DATA_FOLDER);\n"
        "fs.mkdirSync(galleryEarlyUserData, {recursive:true});\n"
        "app.setPath('userData', galleryEarlyUserData);")
    text = replace_exact(text, "let host;\n",
        "let host;\nlet localPlayer;\n"
        "// Diagnostic-only fail-fast watchdog; no changes to user launches.\n"
        "if(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT){\n"
        " setTimeout(()=>{console.error('GALLERY_A2_PACKAGED_STARTUP_TIMEOUT');\n"
        "  app.exit(1);},105000).unref();\n"
        "}")
    text = replace_exact(text,
        "  // Attach before the host's microtask-scheduled first load completes.",
        "  localPlayer=localPlayback.install({electron:require('electron'),win:host.win,\n"
        "    allowMediaUrl:host.setMediaUrl});\n"
        "  // Attach before the host's microtask-scheduled first load completes.")
    text = replace_exact(text,
        "      { label: 'Reload Embedded Interface', accelerator: 'CmdOrCtrl+R', click: reload },",
        "      { label: 'Open Local Video…', accelerator: 'CmdOrCtrl+O',\n"
        "        click: () => localPlayer.choose().catch(error => {\n"
        "          console.error('Gallery local video could not open:',error.message);\n"
        "          dialog.showErrorBox('Gallery local video',\n"
        "            'This file could not be opened safely. Try another local video.');\n"
        "        }) },\n"
        "      { label: 'Reload Embedded Interface', accelerator: 'CmdOrCtrl+R', click: reload },")
    text = replace_exact(text,
        "  showStartupError(error);\n  app.quit();\n",
        "  if(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT){\n"
        "   console.error('GALLERY_A2_PACKAGED_STARTUP_ERROR',error.stack||error);\n"
        "   app.exit(1);\n"
        "  }else{showStartupError(error);app.quit();}\n")
    text = replace_exact(text,
        "  localPlayer=localPlayback.install({electron:require('electron'),win:host.win,\n"
        "    allowMediaUrl:host.setMediaUrl});",
        "  if(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT)\n"
        "   console.log('GALLERY_A2_LOCAL_PROTOCOL_INSTALL_START');\n"
        "  localPlayer=localPlayback.install({electron:require('electron'),win:host.win,\n"
        "    allowMediaUrl:host.setMediaUrl});\n"
        "  if(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT)\n"
        "   console.log('GALLERY_A2_LOCAL_PROTOCOL_INSTALL_OK');")
    # Preserve all packaged GUI assertions, but require a real normal Quit
    # after success; the external 125-second watchdog still fails closed.
    text = replace_exact(text, "    app.exit(ok ? 0 : 1);",
        "    // Success must use the same native Quit path as a real user.\n"
        "    // The existing external watchdog remains mandatory.\n"
        "    if(ok)app.quit();else app.exit(1);")
    # The previous smoke exited before selecting local media and therefore
    # missed the crash in BrowserWindow's post-destruction 'closed' callback.
    # Select a disposable local file after all original GUI assertions,
    # then close the real app through its normal user Quit path.
    text = replace_exact(text,
        "    finish(true, 'PACKAGED_A2_EMPTY_GALLERY_RELOAD_AND_IPC_PASSED',",
        """    const fixture=path.join(process.env.RUNNER_TEMP || dataDir,
      'gallery-a2-selected-local-smoke.mp4');
    if(!fs.statSync(fixture).isFile()||fs.statSync(fixture).size!==1776)
      throw new Error('PACKAGED_A2_REAL_H264_FIXTURE_MISSING');
    // Establish that the same real H.264 fixture decodes in this exact
    // renderer without a custom protocol; never disclose any user file path.
    const fixtureB64=fs.readFileSync(fixture).toString('base64');
    const blobControl=await host.win.webContents.executeJavaScript(`
      (async()=>{
        const bytes=Uint8Array.from(atob('${fixtureB64}'),ch=>ch.charCodeAt(0));
        const source=URL.createObjectURL(new Blob([bytes],{type:'video/mp4'}));
        const v=document.createElement('video');
        v.muted=true;v.preload='metadata';v.src=source;
        v.style.cssText='position:fixed;opacity:0;width:1px;height:1px;pointer-events:none';
        document.body.append(v);
        try{
          const until=Date.now()+14000;
          while(Date.now()<until && !v.error &&
                !(v.readyState>=2 && v.duration>=1.8)){
            await new Promise(resolve=>setTimeout(resolve,80));
          }
          if(v.error || v.readyState<2 || v.duration<1.8)
            throw new Error('PACKAGED_A2_H264_BLOB_CONTROL_FAILED_'+
              JSON.stringify({code:v.error?.code||0,readyState:v.readyState,
                networkState:v.networkState,duration:v.duration}));
          return true;
        }finally{
          v.pause();v.removeAttribute('src');v.load();v.remove();
          URL.revokeObjectURL(source);
        }
      })()`,true);
    if(!blobControl)throw new Error('PACKAGED_A2_H264_BLOB_CONTROL_MISSING');
    console.log('PACKAGED_A2_H264_BLOB_METADATA_PASSED');
    const originalPicker=dialog.showOpenDialog;
    let selected=false;
    try{
      dialog.showOpenDialog=async()=>({canceled:false,filePaths:[fixture]});
      selected=await localPlayer.choose();
    }finally{dialog.showOpenDialog=originalPicker;}
    if(!selected)throw new Error('PACKAGED_A2_LOCAL_MEDIA_SELECTION_FAILED');
    const chosen=await host.win.webContents.executeJavaScript(
      '({selected:document.body.classList.contains("player-view")&&'+
      'document.getElementById("player-area")?.isConnected===true,'+
      'src:document.getElementById("local-video")?.getAttribute("src"),'+
      'customControls:!!document.getElementById("pause-play")&&'+
      '!!document.getElementById("rewind10")&&!!document.getElementById("forward10")&&'+
      '!!document.getElementById("seek")&&!!document.getElementById("volume")&&'+
      '!!document.getElementById("player-settings")&&!!document.getElementById("fullscreen"),'+
      'nativeControls:document.getElementById("local-video")?.controls})');
    const source=new URL(chosen.src||'http://invalid/');
    const pieces=source.pathname.split('/');
    if(!chosen.selected||!chosen.customControls||chosen.nativeControls!==false||
       source.protocol!=='http:'||
       source.hostname!=='127.0.0.1'||Number(source.port)<=0||
       pieces.length!==3||pieces[1]!=='media'||!/^[a-f0-9]{48}$/.test(pieces[2]))
      throw new Error('PACKAGED_A2_SELECTED_VIDEO_RENDERER_MISSING');
    // A real H.264 file must decode AND seek in the packaged Chromium player.
    // The earlier fake MP4 only proved a picker route and missed user failure.
    const decoded=await host.win.webContents.executeJavaScript(`
      (async()=>{
        const v=document.getElementById('local-video');
        const info=()=>({code:v.error?.code||0,
          error:String(v.error?.message||'').slice(0,200),
          networkState:v.networkState,readyState:v.readyState,
          duration:v.duration,currentTime:v.currentTime,
          canPlay:v.canPlayType('video/mp4; codecs="avc1.42E00A"')});
        const wait=async(test,label,timeout=14000)=>{
          const until=Date.now()+timeout;
          while(Date.now()<until){
            if(v.error)throw new Error(label+'_'+JSON.stringify(info()));
            if(test())return;
            await new Promise(resolve=>setTimeout(resolve,80));
          }
          throw new Error(label+'_TIMEOUT_'+JSON.stringify(info()));
        };
        await wait(()=>v.readyState>=2 && v.duration>=1.8,
          'PACKAGED_A2_H264_METADATA');
        v.muted=true;
        const playButton=document.getElementById('pause-play');
        if(playButton?.disabled)throw new Error('PACKAGED_A2_CANONICAL_PLAY_DISABLED');
        playButton.click();
        await wait(()=>!v.paused && v.currentTime>0.08,'PACKAGED_A2_H264_PLAY',3500);
        playButton.click();
        await wait(()=>v.paused,'PACKAGED_A2_CANONICAL_PAUSE',2000);
        const seek=document.getElementById('seek');
        seek.value='650';seek.dispatchEvent(new Event('input',{bubbles:true}));
        await wait(()=>!v.seeking && v.currentTime>=1.2 && v.readyState>=2,
          'PACKAGED_A2_H264_SEEK',4000);
        document.getElementById('rewind10').click();
        await wait(()=>!v.seeking && v.currentTime<.2,
          'PACKAGED_A2_CANONICAL_REWIND',4000);
        document.getElementById('forward10').click();
        await wait(()=>!v.seeking && v.currentTime>1.7,
          'PACKAGED_A2_CANONICAL_FORWARD',4000);
        const volume=document.getElementById('volume');
        volume.value='40';volume.dispatchEvent(new Event('input',{bubbles:true}));
        if(Math.abs(v.volume-.4)>.01||v.muted)
          throw new Error('PACKAGED_A2_CANONICAL_VOLUME_FAILED');
        document.getElementById('mute').click();
        if(!v.muted)throw new Error('PACKAGED_A2_CANONICAL_MUTE_FAILED');
        document.getElementById('mute').click();
        if(v.muted||Math.abs(v.volume-.4)>.01)
          throw new Error('PACKAGED_A2_CANONICAL_UNMUTE_FAILED');
        document.getElementById('player-settings').click();
        const speed=document.querySelector('[data-player-menu="speed"]');
        if(!speed)throw new Error('PACKAGED_A2_CANONICAL_SETTINGS_MISSING');
        speed.click();
        const faster=document.querySelector('[data-player-menu="speed:1.25"]');
        if(!faster)throw new Error('PACKAGED_A2_CANONICAL_SPEED_OPTION_MISSING');
        faster.click();
        if(v.playbackRate!==1.25)
          throw new Error('PACKAGED_A2_CANONICAL_SPEED_FAILED');
        if(!document.getElementById('fullscreen')||
           !document.getElementById('back-from-playback'))
          throw new Error('PACKAGED_A2_CANONICAL_PLAYER_NAV_MISSING');
        return info();
      })()`,true);
    if(decoded.duration<1.8||decoded.currentTime<1.7)
      throw new Error('PACKAGED_A2_H264_NOT_PLAYABLE_'+JSON.stringify(decoded));
    if(!before.equals(fs.readFileSync(path.join(dataDir, 'gallery.sqlite'))))
      throw new Error('PACKAGED_A2_MEDIA_CHANGED_GALLERY_DATABASE');
    console.log('PACKAGED_A2_REAL_H264_PLAY_AND_SEEK_PASSED');
    console.log('PACKAGED_A2_CANONICAL_CONTROLS_PASSED');
    finish(true, 'PACKAGED_A2_EMPTY_GALLERY_RELOAD_AND_IPC_PASSED',""")
    text = replace_exact(text,
        "{ initial: first, reloaded: second, sameGalleryDatabaseBytes: true,",
        "{ initial: first, reloaded: second, sameGalleryDatabaseBytes: true,\n"
        "        selectedLocalVideoForShutdown:true,\n        realH264DecodedAndSeeked:true,")
    main.write_text(text, encoding="utf-8")

    host = app / "standalone-mac/host.cjs"
    text = host.read_text(encoding="utf-8")
    text = replace_exact(text,
        "  const privateSession = session.fromPartition(PRIVATE_PARTITION);",
        "  // Allow one selected-media URL set only by trusted Electron main code.\n"
        "  let allowedMediaUrl = null;\n"
        "  const privateSession = session.fromPartition(PRIVATE_PARTITION);")
    text = replace_exact(text,
        "callback({ cancel: details.url !== trustedUrl });",
        "callback({ cancel: details.url !== trustedUrl &&\n"
        "   details.url !== allowedMediaUrl });")
    text = replace_exact(text,
        "  return { win, reload, trustedUrl, handler };",
        """  const setMediaUrl=url=>{
    if(url!==null){
      if(typeof url!=='string')throw new Error('INVALID_A2_LOCAL_MEDIA_ENDPOINT');
      const parsed=new URL(url), parts=parsed.pathname.split('/');
      if(parsed.protocol!=='http:'||parsed.hostname!=='127.0.0.1'||
         !parsed.port||parsed.username||parsed.password||parsed.search||parsed.hash||
         parts.length!==3||parts[1]!=='media'||!/^[a-f0-9]{48}$/.test(parts[2]))
        throw new Error('INVALID_A2_LOCAL_MEDIA_ENDPOINT');
    }
    allowedMediaUrl=url;
  };
  return { win, reload, trustedUrl, handler, setMediaUrl };""")
    # For the immutable packaged A2 HTML, refresh data in the SAME renderer.
    # Editable development host keeps its original full source loadFile reload.
    text = replace_exact(text, "      await contents.loadFile(uiFile);",
        "      const refreshed=await contents.executeJavaScript(\n"
        "        'window.galleryA2SoftReload?.()');\n"
        "      if(refreshed!==true)\n"
        "        throw new Error('PACKAGED_A2_IN_PLACE_REFRESH_FAILED');")
    host.write_text(text, encoding="utf-8")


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
    # Copy a checksum-pinned genuine H.264 video to the disposable runner temp.
    # This file is NOT packaged, does not touch user media or canonical assets.
    media_bytes = CI_H264_MP4.read_bytes()
    if len(media_bytes) != 1776 or hashlib.sha256(media_bytes).hexdigest() != CI_H264_SHA256:
        raise ValueError("A2 H264 smoke fixture failed immutable checksum")
    fixture = root.parent / "gallery-a2-selected-local-smoke.mp4"
    if fixture.exists():
        raise ValueError("Refusing to overwrite an existing A2 media fixture")
    fixture.write_bytes(media_bytes)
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
    prefill_native_navigation(html)
    install_local_player_stage(app)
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
        "standalone-mac/local-playback.cjs",
        "integration/gallery-store.cjs",
        "integration/snapshot.cjs",
        "package.json",
    ]
    if len(set(runtime_files)) != 8:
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
        "local_playback": "picker-selected-loopback-only-ranged-stream",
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
