"""Exercise the browser audio graph offline with constant test signals on Linux."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

CHROME = shutil.which("google-chrome") or shutil.which("chromium")


class SetAudio(unittest.TestCase):
    @unittest.skipUnless(sys.platform=="linux" and CHROME,"Linux Chrome required")
    def test_saved_playlist_audio(self):
        tests = Path(__file__).resolve().parent
        source = (tests.parent/"dashboard/ui.js").read_text("utf8")
        fixture = (tests/"fixtures/dj-studio-example.m3u8").read_text("utf8")
        functions = []
        for name in ("djImport","djAssign","djMatch","djKey","djIndex","parsePlaylist",
                     "djSeconds","weekSetBlock","weekPreviewRows","djProblem","djLayout",
                     "djPair","bassTiming","levelAt","wirePreview","djWire"):
            start = source.index("function "+name+"(")
            functions.append(source[start:source.index("\n}",start)+2])
        js = "\n".join(functions)+"\nconst fixture="+json.dumps(fixture)+";\n"+"""
        (async()=>{
          const items=[0,1,2].map(i=>({id:String(i+1).repeat(24),artist:"Test",title:"Titel "+i,ms:24000}));
          const {doc}=djImport(fixture,"DJ.Studio","test.m3u8",djIndex(items));
          localStorage.setItem("week",JSON.stringify(weekSetBlock(doc.name,doc.rows)));
          const rows=weekPreviewRows(JSON.parse(localStorage.getItem("week")).songs);
          const slots=djLayout(rows),hz=8000;
          const ctx=new OfflineAudioContext(1,53*hz,hz);
          rows.forEach((r,i)=>{
            const src=ctx.createBufferSource();
            src.buffer=ctx.createBuffer(1,24*hz,hz);
            src.buffer.getChannelData(0).fill(Number(r.id[0])/10);
            djWire(ctx,src,ctx.destination,rows,slots,i,0);
          });
          const pcm=(await ctx.startRendering()).getChannelData(0);
          return [1,18,21,34,40,51,52.5].map(t=>Math.round(pcm[t*hz]*100));
        })().then(v=>fetch("/result",{method:"POST",body:JSON.stringify(v)}))
          .catch(()=>fetch("/result",{method:"POST",body:"[]"}));
        """
        result=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def do_GET(self):
                if self.path!="/":
                    return self.send_error(404)
                self.send_response(200)
                self.send_header("Content-Type","text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(("<script>"+js+"</script>").encode())
            def do_POST(self):
                if self.path!="/result":
                    return self.send_error(404)
                result.append(json.loads(self.rfile.read(min(256,int(self.headers["Content-Length"])))))
                self.send_response(204)
                self.end_headers()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp, HTTPServer(("127.0.0.1",0),Handler) as server:
            server.timeout=.25
            with subprocess.Popen([CHROME,"--headless","--no-first-run","--disable-background-networking",
                                   "--user-data-dir="+temp,f"http://127.0.0.1:{server.server_port}/"],
                                  stderr=subprocess.DEVNULL) as chrome:
                try:
                    end=time.monotonic()+20
                    while not result and time.monotonic()<end and chrome.poll() is None:
                        server.handle_request()
                finally:
                    chrome.terminate()
            self.assertEqual(result,[[30,20,10,15,20,20,0]])
