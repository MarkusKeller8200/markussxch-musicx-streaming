"""Read-only pilot UIs on Docker's explicitly published ports."""
from http.server import ThreadingHTTPServer
import sys
import os
from ipaddress import IPv4Address
import json
from pathlib import Path

if __name__ == "__main__":
    address = IPv4Address(os.getenv("MXT_BIND", "127.0.0.1"))
    if not address.is_private or address.is_unspecified or address.is_link_local or address.is_reserved:
        raise ValueError("Use loopback or a private NAS address")
    web_port = int(os.getenv("MXT_MONITOR_PORT", "18081"))
    player_port = int(os.getenv("MXT_PLAYER_PORT", "18082"))
    if not (1024 <= web_port <= 65535 and 1024 <= player_port <= 65535 and web_port != player_port):
        raise ValueError("Invalid NAS ports")
    player_host = f"{address}:{player_port}"
    if sys.argv[1] == "player":
        from player import Listener as Handler, PORT
        Handler.tls_host = player_host
    else:
        from dashboard import Monitor, PORT, FILES

        page = Path("/tmp/standalone.html")
        page.write_text(Path("dashboard/standalone.html").read_text().replace("127.0.0.1:18082", player_host))
        FILES["/"] = (str(page), "text/html; charset=utf-8")
        FILES["/standalone.js"] = ("dashboard/standalone.js", "text/javascript")
        FILES["/standalone.css"] = ("dashboard/standalone.css", "text/css")

        class Handler(Monitor):
            monitor_host = f"{address}:{web_port}"

            def do_POST(self):
                self.send_error(405)

            def do_GET(self):
                # No Windows controls or host catalogue in the standalone pilot.
                path = self.path.partition("?")[0]
                if path == "/api/transfer":
                    if self.headers.get_all("Host") != [self.monitor_host]:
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
