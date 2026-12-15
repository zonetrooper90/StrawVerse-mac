#!/usr/bin/env python3
"""A2 read-only SRT/WebVTT sidecar compatibility proof in actual staged player.

Uses existing subtitle conversion and existing Gallery browser TextTrack UI.
Tracks are injected strictly by the TEST using in-memory Blob URLs after loading
the approved temporary A2 renderer. No native picker, filesystem capability,
persistent sidecar permission or Gallery runtime edit is created here.
"""
import hashlib
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
GALLERY=ROOT/'gallery'
fixture_helpers=runpy.run_path(str(GALLERY/'ci/a2-chromium-player.py'))
LoopbackServer=fixture_helpers['LoopbackServer']
FIXTURE=fixture_helpers['FIXTURE']
EXPECTED_SHA=fixture_helpers['EXPECTED_SHA']
TOKEN='c'*48

def check(ok, name):
    assert ok,name
    print('PASS:',name,flush=True)

def convert_srt(s):
    # Use the exact pre-existing Node implementation; no Python reimplementation.
    script=("const fs=require('node:fs');"
            "const s=require('./gallery/app/subtitles.js');"
            "process.stdout.write(s.toWebVtt(fs.readFileSync(0,'utf8')));")
    return subprocess.run(['node','-e',script],input=s,text=True,
                          capture_output=True,check=True,cwd=ROOT).stdout

def main():
    check(hashlib.sha256(FIXTURE.read_bytes()).hexdigest()==EXPECTED_SHA,
          'original immutable disposable H264 fixture')
    source=(GALLERY/'mac-local-test/local-playback.cjs').read_text(encoding='utf-8')
    marker='const playerScript=String.raw'+chr(96)
    check(source.count(marker)==1,'native A2 entrypoint unique')
    injection=source.split(marker,1)[1].split(chr(96)+';',1)[0]
    check('window.galleryOpenLocalVideo' in injection,
          'inject original native A2 renderer script verbatim')

    srt=('\ufeff1\r\n00:00:00,100 --> 00:00:01,600\r\n'
         'こんにちは世界 🌸\r\n第二行: ÆØÅ\r\n')
    japanese=convert_srt(srt)
    danish='WEBVTT\n\n00:00:00.250 --> 00:00:01.450\nHej æøå — undertekst\n'
    check(japanese.startswith('WEBVTT\n\n') and 'こんにちは世界 🌸' in japanese,
          'SRT conversion retains Unicode dialogue and timing')
    with tempfile.TemporaryDirectory(prefix='gallery-a2-subtitle-test-') as name:
        tmp=Path(name)
        stage=tmp/'stage'
        subprocess.run([sys.executable,str(GALLERY/'mac-local-test/stage-package.py'),
                        '--out',str(stage)],cwd=ROOT,check=True)
        html=stage/'app/standalone-mac/Gallery-A2-Test.html'
        data=html.read_bytes()
        check(b'media-src file: blob: http://127.0.0.1:*; connect-src' in data,
              'test uses exact source-generated packaged renderer media CSP')
        webm=tmp/'test.webm'
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-nostdin',
                        '-y','-i',str(FIXTURE),'-an','-c:v','libvpx',
                        '-deadline','realtime','-cpu-used','8',str(webm)],check=True)
        check(webm.stat().st_size>1000,'transcoded isolated VP8 playable media')
        server=LoopbackServer(webm)
        server.token=TOKEN
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}/media/{TOKEN}'
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,args=['--no-sandbox'])
                try:
                    page=browser.new_page(viewport={'width':1440,'height':900},
                                          reduced_motion='reduce')
                    errors=[]
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.set_content(html.read_text(encoding='utf-8'),
                                     wait_until='domcontentloaded')
                    page.evaluate(injection)
                    page.evaluate('(x)=>window.galleryOpenLocalVideo(x.url,x.title)',
                                  {'url':url,'title':'SRT and VTT compatibility test'})
                    page.wait_for_function("""() => {
                      const v=document.getElementById('local-video');
                      return isLocalVideoReady && v && v.readyState>=1 && v.duration>1;
                    }""",timeout=15000)
                    check(server.requests>0,'selected video is real local test media')
                    check(page.locator('#local-video track').count()==0,
                          'baseline player has no sidecar or native file access')

                    page.evaluate("""files=>{
                      // Test-owned in-memory WebVTT, not a local-file permission.
                      const video=document.getElementById('local-video');
                      window.__A2SubtitleTestAssets=[];
                      for(const item of files){
                       const src=URL.createObjectURL(new Blob([item.text],{
                         type:'text/vtt;charset=utf-8'}));
                       const track=document.createElement('track');
                       track.kind='subtitles';
                       track.srclang=item.lang;
                       track.label=item.label;
                       track.src=src;
                       window.__A2SubtitleTestAssets.push({track,src});
                       video.appendChild(track);
                      }
                    }""",[
                        {'text':japanese,'lang':'ja','label':'日本語 <not-html>'},
                        {'text':danish,'lang':'da','label':'Dansk'},
                    ])
                    page.wait_for_function("""() => {
                      const v=document.getElementById('local-video');
                      return v.textTracks.length===2 &&
                        v.textTracks[0].mode==='showing' &&
                        document.querySelectorAll('#local-video track').length===2 &&
                        document.querySelector('#local-video track').readyState===2;
                    }""",timeout=12000)
                    check(page.evaluate("""() => {
                      const t=document.getElementById('local-video').textTracks;
                      return t[0].cues.length===1 &&
                        t[0].cues[0].text.includes('こんにちは世界 🌸') &&
                        t[0].cues[0].startTime===.1 &&
                        t[0].cues[0].endTime===1.6;
                    }"""),'Chromium decoded actual SRT-origin TextTrack with Unicode and cue timing')
                    page.evaluate("""() => {
                      document.getElementById('local-video').currentTime=.6;
                    }""")
                    page.wait_for_function("""() => {
                      const t=document.getElementById('local-video').textTracks[0];
                      return t.activeCues && t.activeCues.length===1 &&
                        t.activeCues[0].text.includes('こんにちは世界');
                    }""",timeout=5000)
                    check(True,'Japanese cue active after seeking in the real selected video')

                    page.locator('#player-settings').click()
                    page.locator('[data-player-menu="subtitles"]').click()
                    check(page.locator('[data-player-menu="subtitle:track-0"]').count()==1
                          and page.locator('[data-player-menu="subtitle:track-1"]').count()==1
                          and page.locator('[data-player-menu="subtitle:off"]').count()==1,
                          'canonical settings expose both attached tracks and Off')
                    check(page.locator('#player-settings-popover not-html').count()==0,
                          'track label safely escaped, never interpreted as HTML')
                    page.locator('[data-player-menu="subtitle:off"]').click()
                    check(page.evaluate("""() => {
                      const list=document.getElementById('local-video').textTracks;
                      return !playerSubtitleState.enabled &&
                        [...list].every(t=>t.mode==='disabled');
                    }"""),'Off disables all active subtitle tracks')
                    page.locator('[data-player-menu="subtitles"]').click()
                    page.locator('[data-player-menu="subtitle:track-0"]').click()
                    check(page.evaluate("""() => {
                      const t=document.getElementById('local-video').textTracks;
                      return playerSubtitleState.enabled &&
                        t[0].mode==='showing' && t[1].mode==='disabled';
                    }"""),'restoring selected Japanese subtitles preserves track ownership')

                    page.locator('[data-player-menu="subtitles"]').click()
                    page.locator('[data-player-menu="subtitle:track-1"]').click()
                    page.wait_for_function("""() => {
                      const v=document.getElementById('local-video'), t=v.textTracks;
                      return t[0].mode==='disabled' && t[1].mode==='showing' &&
                        t[1].cues && t[1].cues.length===1;
                    }""",timeout=10000)
                    page.evaluate("""() => document.getElementById('local-video').currentTime=.65""")
                    page.wait_for_function("""() => {
                      const t=document.getElementById('local-video').textTracks[1];
                      return t.activeCues && t.activeCues.length===1 &&
                        t.activeCues[0].text.includes('æøå');
                    }""",timeout=5000)
                    check(True,'selecting Danish WebVTT switches displayed cue after seek')
                    page.keyboard.press('Escape')
                    check(page.locator('#player-settings-popover').count()==0,
                          'player settings close without trapping focus')

                    # Since no native subtitle import has yet been implemented,
                    # cleanup is intentionally test-owned and verified as such.
                    page.evaluate("""() => {
                      for(const {track,src} of window.__A2SubtitleTestAssets){
                        track.remove();
                        URL.revokeObjectURL(src);
                      }
                      window.__A2SubtitleTestAssets.length=0;
                    }""")
                    page.wait_for_function("""() => document.getElementById('local-video').textTracks.length===0""")
                    check(page.evaluate("window.__A2SubtitleTestAssets.length===0"),
                          'test revokes its disposable subtitle objects and detaches tracks')
                    page.locator('#back-from-playback').click()
                    page.wait_for_function("""() => !state.playback && !sfPlayerSession && screen.hidden""")
                    check(page.evaluate("""() => {
                      const v=document.getElementById('local-video');
                      return !v || (!v.hasAttribute('src') && v.readyState===0);
                    }"""),'Back retires selected video without leaving a live decoder')
                    page.evaluate('(x)=>window.galleryOpenLocalVideo(x.url,x.title)',
                                  {'url':url,'title':'New player without subtitles'})
                    page.wait_for_function("""() => isLocalVideoReady""",timeout=15000)
                    check(page.evaluate("""() => {
                      const v=document.getElementById('local-video');
                      return !v.querySelector('track') && v.textTracks.length===0;
                    }"""),'next selection has no stale subtitle tracks')
                    check(not errors,'no uncaught browser errors: '+repr(errors))
                    page.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
    print('PASS: isolated SRT/WebVTT sidecar/track contract; native A2 integration NOT implemented')

if __name__=='__main__':
    main()
