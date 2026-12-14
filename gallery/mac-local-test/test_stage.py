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
            self.assertIn("http://127.0.0.1:", module_text)
            self.assertNotIn("gallery-local://", module_text)
            self.assertIn("const contents=win.webContents;", module_text)
            self.assertIn("contents.removeListener('did-finish-load',inject)", module_text)
            self.assertNotIn("win.webContents.removeListener('did-finish-load',inject)", module_text)
            self.assertIn("code===2?'Local video could not be read.'", module_text)
            self.assertIn("code===3?'Video decoding failed.'", module_text)
            self.assertIn("'Content-Range'", module_text)
            self.assertIn("crypto.randomBytes(24).toString('hex')", module_text)
            self.assertIn("listener.listen(0,'127.0.0.1'", module_text)
            self.assertIn("const onRequest=(req,res)=>", module_text)
            self.assertIn("req.headers.host!==endpoint.host", module_text)
            self.assertIn("req.headers.origin!=='null'", module_text)
            self.assertIn("server=await startServer()", module_text)
            self.assertIn("closeAllConnections()", module_text)
            self.assertIn("video.crossOrigin='anonymous'", module_text)
            self.assertIn("state.playback={galleryA2Local:true", module_text)
            self.assertIn("GALLERY_A2_CANONICAL_PLAYER_NOT_MOUNTED", module_text)
            self.assertNotIn("gallery-local-player{position:fixed", module_text)
            self.assertIn("showOpenDialog(win", module_text)
            self.assertNotIn("https://", module_text)
            self.assertNotIn("registerSchemesAsPrivileged", module_text)
            self.assertNotIn("electron.net.fetch", module_text)
            self.assertEqual(proof["local_playback"],
                             "picker-selected-loopback-only-ranged-stream")
            self.assertIn("details.url !== allowedMediaUrl", host)
            self.assertIn("window.galleryA2SoftReload?.()", host)
            self.assertIn("PACKAGED_A2_IN_PLACE_REFRESH_FAILED", host)
            self.assertNotIn("await contents.loadFile(uiFile);", host)
            self.assertIn("Promise.resolve().then(() => contents.loadFile(uiFile))", host)
            # Original editable development host retains actual source reload.
            original_host = (HERE.parent / "standalone-mac/host.cjs").read_text()
            self.assertIn("await contents.loadFile(uiFile);", original_host)
            self.assertIn("setMediaUrl=url=>", host)
            self.assertIn("parsed.hostname!=='127.0.0.1'", host)
            self.assertIn("Open Local Video", (app / "standalone-mac/main.cjs").read_text())
            staged_main = (app / "standalone-mac/main.cjs").read_text()
            # Preserve the Gallery-owned profile before Electron readiness.
            self.assertIn("fs.mkdirSync(galleryEarlyUserData, {recursive:true})", staged_main)
            self.assertIn("app.setPath('userData', galleryEarlyUserData)", staged_main)
            self.assertNotIn("localPlayback.setupScheme", staged_main)
            self.assertLess(staged_main.index("fs.mkdirSync(galleryEarlyUserData"),
                            staged_main.index("app.setPath('userData', galleryEarlyUserData)"))
            self.assertLess(staged_main.index("app.setPath('userData', galleryEarlyUserData)"),
                            staged_main.index("app.whenReady().then"))
            self.assertIn("path.join(app.getPath('appData'), DATA_FOLDER)", staged_main)
            # Original real-GUI/normal Quit gates stay unchanged.
            self.assertNotIn("process.exit(smokeExitCode)", staged_main)
            self.assertIn("allowMediaUrl:host.setMediaUrl", staged_main)
            self.assertIn("PACKAGED_A2_SELECTED_VIDEO_RENDERER_MISSING", staged_main)
            self.assertNotIn("process.exit(ok ? 0 : 1)", staged_main)
            self.assertIn("if(ok)app.quit();else app.exit(1);", staged_main)
            self.assertIn("PACKAGED_A2_LOCAL_MEDIA_SELECTION_FAILED", staged_main)
            self.assertIn("selectedLocalVideoForShutdown:true", staged_main)
            self.assertIn("realH264DecodedAndSeeked:true", staged_main)
            self.assertIn("PACKAGED_A2_REAL_H264_PLAY_AND_SEEK_PASSED", staged_main)
            self.assertIn("PACKAGED_A2_CANONICAL_CONTROLS_PASSED", staged_main)
            self.assertIn("PACKAGED_A2_CANONICAL_UNMUTE_FAILED", staged_main)
            self.assertIn("PACKAGED_A2_CANONICAL_SPEED_FAILED", staged_main)
            self.assertIn("PACKAGED_A2_MEDIA_CHANGED_GALLERY_DATABASE", staged_main)
            self.assertIn("PACKAGED_A2_H264_BLOB_METADATA_PASSED", staged_main)
            self.assertIn("PACKAGED_A2_SAME_DOCUMENT_RELOAD_PASSED", staged_main)
            self.assertIn("PACKAGED_A2_RELOAD_REMOUNTED_WINDOW_", staged_main)
            self.assertIn("reloadNavigations!==0", staged_main)
            self.assertIn("PACKAGED_A2_H264_BLOB_CONTROL_FAILED", staged_main)
            self.assertNotIn("Buffer.from('0000001866747970", staged_main)
            self.assertIn("app.exit(ok ? 0 : 1)", (HERE / "main.cjs").read_text())
            self.assertNotIn("process.exit(ok ? 0 : 1)", (HERE / "main.cjs").read_text())
            html = app / "standalone-mac/Gallery-A2-Test.html"
            self.assertEqual(proof["renderer_html_sha256"], module.sha256(html))
            csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', html.read_text())
            self.assertIsNotNone(csp)
            self.assertIn("media-src file: blob: http://127.0.0.1:*", csp.group(1))
            self.assertIn("default-src 'none'", csp.group(1))
            self.assertIn("connect-src 'none'", csp.group(1))
            self.assertIn("img-src data:", csp.group(1))
            self.assertNotIn("http:", csp.group(1).replace("http://127.0.0.1:*", ""))
            self.assertNotIn("https:", csp.group(1))
            self.assertIn(b"const demo=[];", html.read_bytes())
            self.assertIn(b"window.galleryA2SoftReload=()=>refreshA2NativeView()", html.read_bytes())
            self.assertIn(b"refreshGeneration=0", html.read_bytes())
            self.assertIn(b"galleryA2Local", html.read_bytes())
            self.assertIn(b"window.galleryA2LocalSelection=null", html.read_bytes())
            self.assertIn(b"Selected from your Mac", html.read_bytes())
            self.assertIn(b"Use Cmd+O to open a local video", html.read_bytes())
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
        with tempfile.TemporaryDirectory(prefix="gallery-loopback-player-contract-") as directory:
            location = Path(directory)
            output = location / "stage"
            module.stage(output)
            media = location / "user-picked.webm"
            media.write_bytes(b"abcdef")
            script = r"""
const assert=require('node:assert/strict');
const {EventEmitter}=require('node:events');
const http=require('node:http');
const player=require(process.argv[1]);
const picked=process.argv[2];
let code='',authorized=[],dialogCanceled=false;
const electron={
 session:{fromPartition:()=>{throw new Error('No Electron media session should be created')}},
 dialog:{showOpenDialog:async()=>dialogCanceled?{canceled:true,filePaths:[]}:
  {canceled:false,filePaths:[picked]}}
};
const win=new EventEmitter();
win.webContents=new EventEmitter();
win.webContents.executeJavaScript=async script=>{code=script};
const contents=win.webContents;
const request=(url,options={})=>new Promise((resolve,reject)=>{
 const chunks=[];
 const req=http.request(url,{method:options.method||'GET',headers:options.headers||{}},res=>{
  res.on('data',chunk=>chunks.push(chunk));
  res.on('end',()=>resolve({status:res.statusCode,headers:res.headers,
    data:Buffer.concat(chunks).toString()}));
 });
 req.on('error',reject);req.end();
});
(async()=>{
 const session=player.install({electron,win,allowMediaUrl:url=>authorized.push(url)});
 assert.equal(win.listenerCount('closed'),0,'no native hook on empty-library startup');
 assert.equal(contents.listenerCount('did-finish-load'),0,'no load hook on startup');
 dialogCanceled=true;
 assert.equal(await session.choose(),false,'canceling picker must be inert');
 assert.equal(authorized.length,0,'cancel may not start HTTP server');
 assert.equal(win.listenerCount('closed'),0,'cancel may not attach native listener');
 dialogCanceled=false;
 assert.equal(await session.choose(),true);
 assert.equal(authorized.length,1,'file selection opens exactly one loopback URL');
 const url=authorized[0];
 assert.match(url,/^http:\/\/127\.0\.0\.1:\d+\/media\/[a-f0-9]{48}$/);
 assert.equal(win.listenerCount('closed'),1);
 assert.equal(contents.listenerCount('did-finish-load'),1);
 assert(code.includes('galleryOpenLocalVideo('),'trusted player must receive new URL');
 assert(code.includes(url),'renderer should receive exactly the authorized URL');
 assert(!code.includes(picked),'absolute user path must never enter renderer');
 const full=await request(url);
 assert.equal(full.status,200);
 assert.equal(full.data,'abcdef');
 assert.equal(full.headers['content-type'],'video/webm');
 assert.equal(full.headers['access-control-allow-origin'],'*');
 const range=await request(url,{headers:{range:'bytes=2-4'}});
 assert.equal(range.status,206);
 assert.equal(range.headers['content-range'],'bytes 2-4/6');
 assert.equal(range.headers['content-length'],'3');
 assert.equal(range.data,'cde');
 const suffix=await request(url,{headers:{range:'bytes=-2'}});
 assert.equal(suffix.status,206);
 assert.equal(suffix.data,'ef');
 assert.equal((await request(url,{method:'HEAD'})).status,200);
 assert.equal((await request(url,{method:'OPTIONS',headers:{origin:'null'}})).status,204);
 assert.equal((await request(url,{headers:{range:'bytes=20-30'}})).status,416);
 assert.equal((await request(url+'/wrong')).status,404);
 assert.equal((await request(url,{method:'POST'})).status,405);
 assert.equal((await request(url,{headers:{host:'untrusted.example'}})).status,404);
 assert.equal((await request(url,{headers:{origin:'https://untrusted.example'}})).status,403);
 // Simulate Electron's post-destruction getter throwing during the close hook.
 Object.defineProperty(win,'webContents',{get(){throw new TypeError('Object has been destroyed')}});
 assert.doesNotThrow(()=>win.emit('closed'));
 assert.equal(authorized.at(-1),null,'close must revoke exact private URL');
 assert.equal(win.listenerCount('closed'),0);
 assert.equal(contents.listenerCount('did-finish-load'),0);
 await new Promise(resolve=>setTimeout(resolve,80));
 await assert.rejects(request(url),'closed loopback listener must be unavailable');
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
            subprocess.run(["node", "-e", script, str(output / "app/standalone-mac/local-playback.cjs"),
                            str(media)], check=True, capture_output=True, timeout=15)

    def test_refuse_source_checkout_output(self):
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            module.stage(HERE / "unsafe-package-stage")


if __name__ == "__main__":
    unittest.main()
