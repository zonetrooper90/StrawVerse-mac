#!/usr/bin/env python3
"""Build-only checks of the isolated Mac test bundle source (not a Mac launch)."""
import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gallery_a2_test_package_stage", HERE / "stage-package.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class GalleryLocalTestStage(unittest.TestCase):
    def test_self_contained_staging_from_authoritative_source(self):
        with tempfile.TemporaryDirectory(prefix="gallery-a2-package-unit-") as directory:
            output = Path(directory) / "stage"
            proof = module.stage(output)
            fixture = output.parent / "gallery-a2-selected-local-smoke.mp4"
            self.assertEqual(fixture.stat().st_size, 1776)
            self.assertEqual(module.sha256(fixture), module.CI_H264_SHA256)
            self.assertIn(b"avc1", fixture.read_bytes())
            app = output / "app"
            self.assertEqual(proof["kind"], "GALLERY_A2_LOCAL_TEST_NOT_RELEASE")
            self.assertEqual(proof["target"], "darwin-arm64")
            self.assertEqual(proof["bundle_id"], "dev.gallery.a2-local-test")
            self.assertFalse(proof["macos_verified"])
            self.assertFalse(proof["signed_or_notarized"])
            package = json.loads((app / "package.json").read_text())
            self.assertEqual(package["main"], "standalone-mac/main.cjs")
            self.assertEqual(package["build"]["appId"], "dev.gallery.a2-local-test")
            self.assertEqual(package["build"]["productName"], "Gallery A2 Local Test")
            self.assertEqual(package["build"]["electronVersion"], "42.5.0")
            self.assertEqual(package["devDependencies"]["electron-builder"], "26.15.3")
            self.assertEqual(package["build"]["mac"]["identity"], "-")
            self.assertEqual(package["build"]["mac"]["target"], ["dmg"])
            self.assertTrue(package["build"]["asar"])
            self.assertFalse(package["build"]["npmRebuild"])
            self.assertEqual(package["scripts"]["package:mac"],
                             "electron-builder --mac dmg --arm64 --publish never")
            self.assertEqual(set(package["build"]["files"]), {
                "standalone-mac/main.cjs", "standalone-mac/host.cjs",
                "standalone-mac/preload.cjs", "standalone-mac/Gallery-A2-Test.html",
                "standalone-mac/local-playback.cjs",
                "integration/gallery-store.cjs", "integration/snapshot.cjs",
                "package.json",
            })
            self.assertTrue((app / "integration/gallery-store.cjs").is_file())
            self.assertTrue((app / "integration/snapshot.cjs").is_file())
            self.assertTrue((app / "standalone-mac/host.cjs").is_file())
            host = (app / "standalone-mac/host.cjs").read_text()
            self.assertIn("nativeSmokeWindow", host)
            self.assertIn("width: 820, height: 550", host)
            self.assertIn("width: 1260, height: 830", host)
            self.assertIn("trafficLightPosition: { ...TRAFFIC_LIGHT_POSITION }", host)
            self.assertIn("backgroundColor: NATIVE_DESKTOP_BACKGROUND", host)
            self.assertIn("NATIVE_DESKTOP_BACKGROUND = '#0a1014'", host)
            self.assertIn("win.invalidateShadow()", host)
            self.assertIn("win.on('resize'", host)
            self.assertIn("win.on('resized'", host)
            self.assertIn("const TRAFFIC_LIGHT_POSITION = Object.freeze({ x:14, y:28 })", host)
            self.assertTrue((app / "standalone-mac/preload.cjs").is_file())
            self.assertTrue((app / "standalone-mac/main.cjs").is_file())
            player = app / "standalone-mac/local-playback.cjs"
            self.assertTrue(player.is_file())
            subprocess.run(["node", "--check", str(player)], check=True,
                           capture_output=True, timeout=10)
            module_text = player.read_text()
            self.assertIn("gallery-local://selected/video", module_text)
            self.assertIn("const contents=win.webContents;", module_text)
            self.assertIn("contents.removeListener('did-finish-load',inject)", module_text)
            self.assertNotIn("win.webContents.removeListener('did-finish-load',inject)", module_text)
            self.assertIn("code===2?'Local video could not be read.'", module_text)
            self.assertIn("code===3?'Video decoding failed.'", module_text)
            self.assertIn("registerSchemesAsPrivileged", module_text)
            self.assertIn("req.url!==VIDEO_URL", module_text)
            self.assertIn("Content-Range", module_text)
            self.assertIn("electron.net.fetch(pathToFileURL(selected.path).href", module_text)
            self.assertIn("bypassCustomProtocolHandlers:true", module_text)
            self.assertIn("corsEnabled:true", module_text)
            self.assertIn("video.crossOrigin='anonymous'", module_text)
            self.assertIn("'Access-Control-Allow-Origin':'*'", module_text)
            self.assertIn("GALLERY_A2_MEDIA_HANDLER_REACHED", module_text)
            self.assertIn("showOpenDialog(win", module_text)
            self.assertNotIn("http://", module_text)
            self.assertNotIn("https://", module_text)
            self.assertEqual(proof["local_playback"],
                             "explicit-file-picker-single-video-prototype")
            self.assertIn("details.url !== 'gallery-local://selected/video'", host)
            self.assertIn("Open Local Video", (app / "standalone-mac/main.cjs").read_text())
            staged_main = (app / "standalone-mac/main.cjs").read_text()
            # Native profile/cache setup must precede protocol registration
            # and Electron ready; keep the directory strictly Gallery-owned.
            self.assertIn("fs.mkdirSync(galleryEarlyUserData, {recursive:true})", staged_main)
            self.assertIn("app.setPath('userData', galleryEarlyUserData)", staged_main)
            self.assertIn("localPlayback.setupScheme(require('electron'))", staged_main)
            self.assertLess(staged_main.index("fs.mkdirSync(galleryEarlyUserData"),
                            staged_main.index("app.setPath('userData', galleryEarlyUserData)"))
            self.assertLess(staged_main.index("app.setPath('userData', galleryEarlyUserData)"),
                            staged_main.index("localPlayback.setupScheme(require('electron'))"))
            self.assertLess(staged_main.index("localPlayback.setupScheme(require('electron'))"),
                            staged_main.index("app.whenReady().then"))
            self.assertIn("path.join(app.getPath('appData'), DATA_FOLDER)", staged_main)
            # The normal packaged smoke keeps its original real-GUI assertions
            # and Electron exit. Do not mask shutdown regressions with process.exit.
            self.assertNotIn("process.exit(smokeExitCode)",
                             (app / "standalone-mac/main.cjs").read_text())
            self.assertIn("if(!protocolInstalled){", module_text)
            self.assertIn("custom=electron.session.fromPartition(partition).protocol;", module_text)
            self.assertIn("custom.handle('gallery-local',onRequest);protocolInstalled=true;", module_text)
            self.assertLess(module_text.index("if(!protocolInstalled){"),
                            module_text.index("custom=electron.session.fromPartition(partition).protocol;"))
            self.assertNotIn("process.exit(ok ? 0 : 1)", staged_main)
            self.assertIn("if(ok)app.quit();else app.exit(1);", staged_main)
            self.assertIn("PACKAGED_A2_LOCAL_MEDIA_SELECTION_FAILED", staged_main)
            self.assertIn("selectedLocalVideoForShutdown:true", staged_main)
            self.assertIn("realH264DecodedAndSeeked:true", staged_main)
            self.assertIn("PACKAGED_A2_REAL_H264_PLAY_AND_SEEK_PASSED", staged_main)
            self.assertIn("PACKAGED_A2_H264_BLOB_METADATA_PASSED", staged_main)
            self.assertIn("PACKAGED_A2_H264_BLOB_CONTROL_FAILED", staged_main)
            self.assertNotIn("Buffer.from('0000001866747970", staged_main)
            self.assertIn("app.exit(ok ? 0 : 1)", (HERE / "main.cjs").read_text())
            self.assertNotIn("process.exit(ok ? 0 : 1)", (HERE / "main.cjs").read_text())
            html = app / "standalone-mac/Gallery-A2-Test.html"
            self.assertEqual(proof["renderer_html_sha256"], module.sha256(html))
            csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', html.read_text())
            self.assertIsNotNone(csp)
            self.assertIn("media-src file: blob: gallery-local:", csp.group(1))
            self.assertIn("default-src 'none'", csp.group(1))
            self.assertIn("connect-src 'none'", csp.group(1))
            self.assertIn("img-src data:", csp.group(1))
            self.assertNotIn("http:", csp.group(1))
            self.assertNotIn("https:", csp.group(1))
            self.assertIn(b"const demo=[];", html.read_bytes())
            self.assertIn(b'body class="gallery-a2-integrated-window" data-theme="ocean"', html.read_bytes())
            self.assertIn(b"clip-path:inset(0 0 0 100%)", html.read_bytes())
            text_html = html.read_text()
            for title in ("discover", "library", "downloads"):
                start = text_html.index('id="nav-' + title + '"')
                self.assertIn('<span class="tab-label-wrap"><svg',
                              text_html[start:start + 700])
            self.assertIn("if(!tab.querySelector('.tab-label-wrap'))", text_html)
            self.assertNotIn("for(const name of ['discover','library','downloads'])document.getElementById('nav-'+name).innerHTML", text_html)
            self.assertIn(b"transition:clip-path .36s", html.read_bytes())
            # The canonical G1 theme has a stronger ID selector than the
            # old A2 class-only search override. Prove BOTH state rules now
            # defeat it, preserving constant box and padding dimensions.
            css = (HERE.parent / "standalone-mac/live-status.css").read_text()
            self.assertIn("grid-template-columns:minmax(0,1fr) max-content minmax(0,1fr)", css)
            self.assertIn("height:70px;min-height:70px;padding:0 14px!important", css)
            self.assertIn("@media(max-width:1100px)", css)
            self.assertIn("body.gallery-a2-integrated-window[data-theme] .top .tabs>.tab::before{\n z-index:0;", css)
            self.assertIn("body.gallery-a2-integrated-window[data-theme] .top .tabs>.tab .tab-label-wrap{\n position:relative;z-index:1;", css)
            self.assertIn("--g1-capsule-width:min(310px,calc(50vw - 215px))", css)
            for selector in (
                r"body\.gallery-a2-integrated-window\[data-theme\] #header-search \.header-search-field",
                r"body\.gallery-a2-integrated-window\[data-theme\] #header-search\.is-open \.header-search-field",
            ):
                match = re.search(selector + r"\s*\{([^}]*)\}", css)
                self.assertIsNotNone(match, f"Missing high-specificity native search rule: {selector}")
                block = match.group(1)
                self.assertIn("width:max(0px,calc(var(--g1-capsule-width) - 40px))", block)
                self.assertIn("padding:0 4px 0 12px", block)
                self.assertNotIn("transition:width", block)
            self.assertIn(b"state.view='discover';", html.read_bytes())
            self.assertIn(b"-webkit-app-region:drag", html.read_bytes())
            self.assertIn(b"border-radius:0!important", html.read_bytes())
            self.assertNotIn(b"const whSeed=[{", html.read_bytes())
            main = (app / "standalone-mac/main.cjs").read_text()
            self.assertIn("app.isPackaged", main)
            self.assertIn("nativeSmokeWindow: Boolean(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT)", main)
            self.assertNotIn("host.win.setBounds({ x:60, y:70, width:820, height:550 })", main)
            self.assertIn("Gallery-A2-Local-Test", main)
            self.assertNotIn("StrawVerse-mac", main)
            self.assertNotIn("database.db", main)
            with self.assertRaisesRegex(ValueError, "empty directory"):
                module.stage(output)


    def test_explicit_selected_file_and_bounded_range_protocol(self):
        with tempfile.TemporaryDirectory(prefix="gallery-local-player-contract-") as directory:
            location = Path(directory)
            output = location / "stage"
            module.stage(output)
            media = location / "user-picked.webm"
            media.write_bytes(b"abcdef")
            script = r"""
const assert=require('node:assert/strict');
const {EventEmitter}=require('node:events');
const media=require(process.argv[1]);
const picked=process.argv[2];
let handler,registered,code,sessionCreationCount=0;
const electron={
 protocol:{registerSchemesAsPrivileged:x=>{registered=x}},
 session:{fromPartition:()=>{sessionCreationCount++;return {protocol:{
  handle:(scheme,fn)=>{assert.equal(scheme,'gallery-local');handler=fn;},
  unhandle:scheme=>assert.equal(scheme,'gallery-local')
 }};}},
 dialog:{showOpenDialog:async()=>({canceled:false,filePaths:[picked]})}
};
const win=new EventEmitter();win.webContents=new EventEmitter();
win.webContents.executeJavaScript=async text=>{code=text};
const contents=win.webContents;
(async()=>{
 media.setupScheme(electron);
 assert.deepEqual(registered.map(x=>x.scheme),['gallery-local']);
 assert.equal(registered[0].privileges.secure,true);
 assert.equal(registered[0].privileges.corsEnabled,true);
 const session=media.install({electron,win,partition:'gallery-standalone-a2-temporary'});
 assert.equal(handler,undefined,'no handler may be active before user selection');
 assert.equal(sessionCreationCount,0,'no Electron media session before file selection');
 assert.equal(win.listenerCount('closed'),0,'no native media listener during empty-library startup');
 assert.equal(win.webContents.listenerCount('did-finish-load'),0,'no load injection during startup');
 const activePicker=electron.dialog.showOpenDialog;
 electron.dialog.showOpenDialog=async()=>({canceled:true,filePaths:[]});
 assert.equal(await session.choose(),false,'canceling picker must be inert');
 assert.equal(sessionCreationCount,0,'cancel may not start media session');
 assert.equal(win.listenerCount('closed'),0,'cancel may not install native window listener');
 assert.equal(win.webContents.listenerCount('did-finish-load'),0,'cancel may not install navigation listener');
 electron.dialog.showOpenDialog=activePicker;
 assert.equal(await session.choose(),true);
 assert.equal(sessionCreationCount,1,'only selected media creates the session');
 assert.equal(win.listenerCount('closed'),1,'valid selection registers window teardown');
 assert.equal(win.webContents.listenerCount('did-finish-load'),1,'valid selection enables reload player injection');
 assert(code.includes('galleryOpenLocalVideo('));
 assert(!code.includes(picked),'absolute file path must not enter renderer');
 const res=await handler(new Request(media.VIDEO_URL,{
  headers:{range:'bytes=2-4'}}));
 assert.equal(res.status,206);
 assert.equal(res.headers.get('content-range'),'bytes 2-4/6');
 assert.equal(res.headers.get('access-control-allow-origin'),'*');
 assert.equal(await res.text(),'cde');
 const forbidden=await handler(new Request('gallery-local://other/video'));
 assert.equal(forbidden.status,404);
 assert.equal((await handler(new Request(media.VIDEO_URL,{
  headers:{range:'bytes=20-30'}}))).status,416);
 // Native fetch must use only the authorized file, preserving source and Range.
 let calls=0;
 electron.net={fetch:async(url,options)=>{
  calls++;
  assert.equal(url,require('node:url').pathToFileURL(require('node:fs').realpathSync(picked)).href);
  assert.equal(options.bypassCustomProtocolHandlers,true);
  assert.equal(options.method,'GET');
  assert.equal(options.headers.Range,'bytes=2-4');
  return new Response('cde',{status:206,headers:{'Content-Range':'bytes 2-4/6'}});
 }};
 const native=await handler(new Request(media.VIDEO_URL,{
  headers:{range:'bytes=2-4'}}));
 assert.equal(native.status,206);
 assert.equal(native.headers.get('access-control-allow-origin'),'*');
 assert.equal(await native.text(),'cde');
 assert.equal(calls,1);
 assert(!code.includes(picked),'native local path cannot cross to renderer');
 delete electron.net;
 // Real Electron throws for win.webContents after BrowserWindow is destroyed.
 Object.defineProperty(win,'webContents',{get(){throw new TypeError('Object has been destroyed')}});
 assert.doesNotThrow(()=>win.emit('closed'),'window destruction must not read the dead getter');
 assert.equal(win.listenerCount('closed'),0,'teardown removes window listener');
 assert.equal(contents.listenerCount('did-finish-load'),0,'teardown removes reload injection');
 assert.equal(sessionCreationCount,1);
 assert.equal((await handler(new Request(media.VIDEO_URL))).status,404);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
            subprocess.run(["node", "-e", script, str(output / "app/standalone-mac/local-playback.cjs"),
                            str(media)], check=True, capture_output=True, timeout=15)

    def test_refuse_source_checkout_output(self):
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            module.stage(HERE / "unsafe-package-stage")


if __name__ == "__main__":
    unittest.main()
