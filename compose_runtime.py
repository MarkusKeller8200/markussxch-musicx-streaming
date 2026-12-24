"""Read-only pilot UIs on Docker's loopback-published ports."""
from http.server import ThreadingHTTPServer
import sys
import json
from pathlib import Path

if __name__ == "__main__":
    if sys.argv[1] == "player":
        from player import Listener as Handler, PORT
    else:
        from dashboard import Monitor, PORT, FILES

        FILES["/"] = ("dashboard/standalone.html", "text/html; charset=utf-8")
        FILES["/standalone.js"] = ("dashboard/standalone.js", "text/javascript")
        FILES["/standalone.css"] = ("dashboard/standalone.css", "text/css")

        class Handler(Monitor):
            def do_POST(self):
                self.send_error(405)

            def do_GET(self):
                # No Windows controls or host catalogue in the standalone pilot.
                path = self.path.partition("?")[0]
                if path == "/api/transfer":
                    if self.headers.get("Host") != "127.0.0.1:18081":
                        return self.send_error(403)
                    try:
                        data = json.loads(Path("/jobs/progress.json").read_bytes())
                        body = json.dumps({k:data[k] for k in ("phase","done","total","remaining","errors","conflicts","at")}).encode()
                    except (OSError,ValueError,KeyError,TypeError):
                        body = b"{}"
                    self.send_response(200)
                    self.send_header("Content-Type","application/json")
                    self.send_header("Cache-Control","no-store")
                    self.send_header("Content-Length",str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if path in FILES or path in ("/api/status","/musicx.mp3"):
                    super().do_GET()
                else:
                    self.send_error(404)

    with ThreadingHTTPServer(("0.0.0.0", PORT), Handler) as server:
        server.serve_forever()
