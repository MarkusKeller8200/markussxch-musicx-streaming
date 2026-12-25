"""Drive the installed dashboard with a short local test tone, never a live mount."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import math
from pathlib import Path
from queue import Queue
import shutil
import subprocess
import tempfile
import threading
import unittest
import wave

import build_info

CHROME = shutil.which("google-chrome") or shutil.which("chromium")

CHECK = """
window.addEventListener('load', async () => {
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  const check = (value, message) => { if (!value) throw Error(message) };
  let result;
  try {
    check(innerWidth === 360, 'mobile viewport');
    const initial = location.hash;
    for(let i=0;i<40 && $('title').textContent!=='Testsignal';i++) await wait(100);
    const title = $('title').textContent;
    check(title === 'Testsignal', 'station metadata');
    await playLive(false, '/tone.wav');
    const playing = audio;
    check(playing && !playing.paused, 'playback did not start');
    const interruptions = [];
    for (const event of ['pause', 'ended', 'error', 'emptied', 'waiting'])
      playing.addEventListener(event, () => interruptions.push(event));
    await wait(300);
    const before = playing.currentTime;
    check(before > 0, 'audio clock did not start');
    $('quickHelp').click();
    check($('helpDialog').open, 'dialog');
    $('helpQuery').value = 'Puffer';
    $('helpQuery').dispatchEvent(new Event('input'));
    check($('helpDialog').querySelector('details[open]'), 'no match');
    await wait(600);
    const during = playing.currentTime;
    $('helpClose').click();
    await wait(400);
    const after = playing.currentTime;
    check(!interruptions.length, 'media events '+interruptions.join(','));
    check($('title').textContent === title && audio === playing && !playing.paused && location.hash === initial && !$('helpDialog').open, 'return');
    check(during-before > 0.25 && after-during > 0.15, 'audio clock stalled');
    result = 'OK '+[before,during,after].map(n=>n.toFixed(3)).join(' ');
  } catch (error) { result = String(error).slice(0,180) }
  await fetch('/result', {method:'POST',body:result});
});
"""


@unittest.skipUnless(CHROME, "Chrome or Chromium unavailable")
class PlaybackTest(unittest.TestCase):
    def test_help_during_playback(self):
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setparams((1, 1, 8000, 0, "NONE", ""))
            wav.writeframes(bytes(128+int(8*math.sin(n*math.pi/10)) for n in range(80000)))
        page = build_info.render(build_info.read("dashboard/index.html"))
        page = page.replace("</head>", '<script defer src="/check.js"></script></head>')
        assets = {
            "/": ("text/html", b'<iframe width="360" height="740" src="/app#system"></iframe>'),
            "/app": ("text/html; charset=utf-8", page.encode()),
            "/check.js": ("text/javascript", CHECK.encode()),
            "/api/status": ("application/json", b'{"live":true,"online":true,"title":"Testsignal"}'),
            "/tone.wav": ("audio/wav", output.getvalue()),
        }
        for name in ("ui", "monitor", "library"):
            for ext, mime in (("js", "text/javascript"), ("css", "text/css")):
                path = "/"+name+"."+ext
                assets[path] = (mime, build_info.read("dashboard"+path).encode())
        results = Queue()

        class Fixture(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path not in assets:
                    return self.send_error(404)
                mime, body = assets[self.path]
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                if self.path != "/result":
                    return self.send_error(404)
                message = self.rfile.read(min(512, int(self.headers["Content-Length"])))
                self.send_response(204)
                self.end_headers()
                results.put(message.decode())

        with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with subprocess.Popen([CHROME, "--headless", "--disable-gpu", "--mute-audio",
                                       "--no-first-run", "--disable-background-networking",
                                       "--autoplay-policy=no-user-gesture-required",
                                       "--user-data-dir="+str(Path(tmp)/"profile"),
                                       f"http://127.0.0.1:{server.server_port}/"],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as browser:
                    try:
                        message = results.get(timeout=25)
                        self.assertTrue(message.startswith("OK "), message)
                        print("Dashboard playback before/during/after help (s):", message, flush=True)
                    finally:
                        browser.terminate()
                        try:
                            browser.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            browser.kill()
            finally:
                server.shutdown()
