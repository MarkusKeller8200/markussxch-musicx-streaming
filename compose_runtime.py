"""Read-only pilot UIs on Docker's loopback-published ports."""
from http.server import ThreadingHTTPServer
import sys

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
                if path in FILES or path in ("/api/status","/musicx.mp3"):
                    super().do_GET()
                else:
                    self.send_error(404)

    with ThreadingHTTPServer(("0.0.0.0", PORT), Handler) as server:
        server.serve_forever()
