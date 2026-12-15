#!/usr/bin/env python3
"""Read-only Chromium proof of the real staged Gallery A2 local-player route.

This is NOT native macOS verification or a Gallery browser release. Build an
isolated A2 renderer, inject the original native picker renderer script without
rewriting it, and serve only a synthetic test video on ephemeral loopback.
"""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

ROOT = Path(__file__).resolve().parents[2]
GALLERY = ROOT / "gallery"
FIXTURE = GALLERY / "mac-local-test/fixtures/h264-baseline-2s.mp4"
EXPECTED_SHA = "9ed44bde70f5634df1d276537213d9727097b1c31ec0f4900debd7dec473f3b7"
TOKEN_A, TOKEN_B = "a" * 48, "b" * 48


def verify(value, name):
    assert value, name
    print("PASS:", name, flush=True)


class LoopbackServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, path):
        super().__init__(("127.0.0.1", 0), MediaHandler)
        self.media = path.read_bytes()
        self.token = TOKEN_A
        self.requests = 0


class MediaHandler(BaseHTTPRequestHandler):
    def log_message(self, _fmt, *_args):
        return

    def do_GET(self):
        self.respond()

    def do_HEAD(self):
        self.respond()

    def do_OPTIONS(self):
        self.respond()

    def respond(self):
        if self.path != "/media/" + self.server.token:
            self.send_error(404)
            return
        if self.command == "OPTIONS":
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Range")
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
            self.end_headers()
            return
        data = self.server.media
        start, end = 0, len(data) - 1
        status = 200
        header = self.headers.get("Range")
        if header is not None:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
            if not match or (not match[1] and not match[2]):
                self.send_error(416)
                return
            if not match[1]:
                n = int(match[2])
                if n <= 0:
                    self.send_error(416)
                    return
                start = max(0, len(data) - n)
            else:
                start = int(match[1])
                end = min(len(data) - 1, int(match[2])) if match[2] else end
            if start >= len(data) or end < start:
                self.send_error(416)
                return
            status = 206
        self.server.requests += 1
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Type", "video/webm")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
        self.end_headers()
        if self.command == "GET":
            try:
                self.wfile.write(data[start:end + 1])
            except (BrokenPipeError, ConnectionResetError):
                pass


def video(page):
    return page.evaluate("""() => {
      const v=document.getElementById('local-video');
      return {ready:isLocalVideoReady,paused:v.paused,time:v.currentTime,
        duration:v.duration,volume:v.volume,muted:v.muted,rate:v.playbackRate,
        error:v.error?.code||null,controls:v.hasAttribute('controls')};
    }""")


def main():
    verify(hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == EXPECTED_SHA,
           "synthetic fixture hash unchanged")
    native_source = (GALLERY / "mac-local-test/local-playback.cjs").read_text()
    delimiter = chr(96)
    marker = "const playerScript=String.raw" + delimiter
    verify(native_source.count(marker) == 1, "unique original native player script")
    injection = native_source.split(marker, 1)[1].split(delimiter + ";", 1)[0]
    verify("window.galleryOpenLocalVideo" in injection,
           "original native renderer entrypoint extracted without patching")
    with tempfile.TemporaryDirectory(prefix="gallery-a2-browser-") as directory:
        tmp = Path(directory)
        # The real packaged A2 stage (unlike the editable generic preview)
        # contains the approved, narrowly scoped CSP permission for ephemeral
        # 127.0.0.1 media ports. Rehearse that exact source-generated renderer,
        # not a looser browser mock or a hand-edited release HTML.
        staged = tmp / "native-stage"
        subprocess.run([sys.executable, str(GALLERY / "mac-local-test/stage-package.py"),
                        "--out", str(staged)], cwd=ROOT, check=True)
        html = staged / "app/standalone-mac/Gallery-A2-Test.html"
        data = html.read_bytes()
        verify(b"const demo=[];" in data and
               b"window.galleryStandalone.readSnapshot" in data and
               b"media-src file: blob: http://127.0.0.1:*; connect-src 'none'" in data,
               "exact disposable packaged A2 renderer with approved loopback CSP")
        verify((staged / "app/standalone-mac/local-playback.cjs").read_bytes() ==
               (GALLERY / "mac-local-test/local-playback.cjs").read_bytes(),
               "packaged native player injection source remains byte identical")
        webm = tmp / "fixture.webm"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
                        "-y", "-i", str(FIXTURE), "-an", "-c:v", "libvpx",
                        "-deadline", "realtime", "-cpu-used", "8", str(webm)],
                       check=True)
        verify(webm.stat().st_size > 1000, "real VP8 video fixture decoded from synthetic original")
        server = LoopbackServer(webm)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def url(token):
                return f"http://127.0.0.1:{server.server_port}/media/{token}"

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
                try:
                    page = browser.new_page(viewport={"width": 1440, "height": 900},
                                            reduced_motion="reduce")
                    errors = []
                    failed_requests = []
                    page.on("pageerror", lambda exc: errors.append(str(exc)))
                    page.on("requestfailed", lambda req: failed_requests.append(
                        {"url": req.url, "failure": req.failure}))
                    # Match the original Gallery Chromium suites: install the staged
                    # renderer into an opaque browser document. Native file://
                    # security/transport remains a separate required Mac gate.
                    page.set_content(html.read_text(encoding="utf-8"),
                                     wait_until="domcontentloaded")
                    page.wait_for_selector("#nav-discover")
                    verify(page.locator("#local-video").count() == 0,
                           "no fictional player before explicit selection")
                    page.evaluate(injection)
                    verify(page.evaluate("window.galleryLocalPlayerReady === true"),
                           "same injected native player route present")
                    denied = page.evaluate("""u => {
                      try {window.galleryOpenLocalVideo(u,'Rejected');return false;}
                      catch(e){return e.message==='INVALID_A2_SELECTED_VIDEO';}
                    }""", "https://example.com/media/" + TOKEN_A)
                    verify(denied and page.locator("#local-video").count() == 0,
                           "external URL denied without mutating navigation")

                    title = "Synthetic local video <&> regression"
                    page.evaluate("(x) => window.galleryOpenLocalVideo(x.url,x.title)",
                                  {"url": url(TOKEN_A), "title": title})
                    try:
                        page.wait_for_function("""() => {
                          const v=document.getElementById('local-video');
                          return isLocalVideoReady && v && v.readyState>=1 &&
                            Number.isFinite(v.duration) && v.duration>1;
                        }""", timeout=15000)
                    except PlaywrightTimeoutError as error:
                        info = page.evaluate("""() => {
                          const v=document.getElementById('local-video');
                          return {player:Boolean(v),isLocalVideoReady,
                            video:v&&{networkState:v.networkState,readyState:v.readyState,
                              duration:v.duration,currentSrc:v.currentSrc,
                              error:v.error&&{code:v.error.code,message:v.error.message},
                              canPlayWebm:v.canPlayType('video/webm; codecs=\"vp8\"')},
                            phase:document.body.dataset.galleryA2};
                        }""")
                        raise AssertionError("REAL_MEDIA_METADATA_TIMEOUT " +
                                             repr({"info":info,"requests":server.requests,
                                                   "pageErrors":errors,"failed":failed_requests})) from error
                    v = video(page)
                    verify(v["ready"] and not v["controls"] and v["error"] is None,
                           "real HTML5 video in canonical player, no native browser controls")
                    verify(page.locator(".playback-title-inline strong").inner_text() == title
                           and page.locator(".playback-title-inline script").count() == 0,
                           "untrusted file title escaped by canonical player")
                    verify(all(page.locator("#" + control).count() == 1 for control in
                               ["pause-play", "timeline", "seek", "rewind10", "forward10",
                                "volume", "mute", "player-settings", "fullscreen",
                                "back-from-playback"]),
                           "complete original playback and navigation controls present")
                    verify(server.requests > 0, "Chromium requested real loopback video bytes")

                    page.locator("#pause-play").click()
                    page.wait_for_function("() => !document.getElementById('local-video').paused")
                    verify(not video(page)["paused"], "canonical Play button starts real media")
                    page.locator("#pause-play").click()
                    page.wait_for_function("() => document.getElementById('local-video').paused")
                    verify(video(page)["paused"], "canonical Pause button pauses real media")

                    page.locator("#seek").evaluate("""el => {
                      el.value='500';el.dispatchEvent(new Event('input',{bubbles:true}));
                    }""")
                    page.wait_for_function("""() => {
                      const v=document.getElementById('local-video');
                      return Math.abs(v.currentTime-v.duration/2)<.18;
                    }""")
                    verify(True, "seek range moves real media to midpoint")
                    page.locator("#rewind10").click()
                    page.wait_for_function("() => document.getElementById('local-video').currentTime<.15")
                    page.locator("#forward10").click()
                    page.wait_for_function("""() => {
                      const v=document.getElementById('local-video');
                      return v.duration-v.currentTime<.15;
                    }""")
                    verify(True, "rewind and forward buttons move the actual media position")

                    page.locator("#volume").evaluate("""el => {
                      el.value='34';el.dispatchEvent(new Event('input',{bubbles:true}));
                    }""")
                    verify(abs(video(page)["volume"]-.34)<.005,
                           "original volume slider adjusts real media volume")
                    page.locator("#mute").click()
                    verify(video(page)["muted"] and
                           page.locator("#mute").get_attribute("aria-label") == "Unmute",
                           "mute updates actual audio and accessible label")
                    page.locator("#mute").click()
                    verify(not video(page)["muted"] and abs(video(page)["volume"]-.34)<.005,
                           "unmute restores user-selected volume")

                    page.locator("#player-settings").click()
                    page.locator('[data-player-menu="speed"]').click()
                    page.locator('[data-player-menu="speed:1.25"]').click()
                    verify(abs(video(page)["rate"]-1.25)<.001,
                           "original settings change actual playback speed")
                    page.keyboard.press("Escape")
                    verify(page.locator("#player-settings-popover").count() == 0,
                           "Escape dismisses player settings")

                    page.locator("#local-video").evaluate("el => el.dataset.sessionMarker='first'")
                    page.locator("#back-from-playback").click()
                    page.wait_for_function("""() => {
                      const v=document.getElementById('local-video');
                      return !state.playback && screen.hidden && !sfPlayerSession &&
                        !isLocalVideoReady && !document.body.classList.contains('player-view') &&
                        (!v || (!v.hasAttribute('src') && v.paused && v.readyState===0));
                    }""", timeout=8000)
                    verify(page.evaluate("state.view==='discover'"),
                           "Back retires decoder, hides retained screen and restores Discover")
                    server.token = TOKEN_B
                    try:
                        urllib.request.urlopen(url(TOKEN_A), timeout=2)
                        old_denied = False
                    except urllib.error.HTTPError as error:
                        old_denied = error.code == 404
                    verify(old_denied, "loopback fixture rejects previous media token")
                    page.evaluate("(x) => window.galleryOpenLocalVideo(x.url,x.title)",
                                  {"url": url(TOKEN_B), "title": "Second local video"})
                    page.wait_for_function("() => isLocalVideoReady", timeout=15000)
                    verify(page.locator("#local-video").get_attribute("data-session-marker") is None
                           and page.locator(".playback-title-inline strong").inner_text() ==
                           "Second local video",
                           "second selection creates fresh player session")
                    page.evaluate("window.galleryA2SoftReload()")
                    page.wait_for_function("""() => {
                      const v=document.getElementById('local-video');
                      return !state.playback && screen.hidden && !sfPlayerSession &&
                        !isLocalVideoReady && (!v ||
                         (!v.hasAttribute('src') && v.paused && v.readyState===0));
                    }""", timeout=8000)
                    verify(page.evaluate("state.view === 'discover'"),
                           "same-document soft reload retires player and returns to Discover")
                    verify(not errors, "zero uncaught browser errors: " + repr(errors))
                    page.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)
    print("PASS: staged A2 Chromium selected-video regression; macOS checks still required")


if __name__ == "__main__":
    main()
