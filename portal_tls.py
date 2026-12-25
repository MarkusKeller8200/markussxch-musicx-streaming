"""Two independent HTTPS listeners. No Icecast administration or raw dashboard port."""
from http.server import ThreadingHTTPServer
import os
from pathlib import Path
import re
import ssl
import sys


class SecureServer(ThreadingHTTPServer):
    def finish_request(self, request, address):
        request.settimeout(15)
        try:
            with self.context.wrap_socket(request, server_side=True) as channel:
                super().finish_request(channel, address)
        except (ssl.SSLError, TimeoutError, ConnectionError):
            return


def main(kind):
    if kind == "portal":
        from portal import Portal as Handler, DB
        from portal_accounts import Accounts, admin_keys
        port = 18083
        name = os.environ.get("MXT_PORTAL_NAME", "localhost")
        if not DB.is_file():
            raise SystemExit("Zuerst ein Konto im Portal-Volume einrichten.")
        accounts = Accounts(DB)
        accounts.keys = admin_keys(Path("/access/admin-codes.json"))
    elif kind == "player":
        from player import Listener as Handler
        port = 18084
        name = os.environ.get("MXT_PLAYER_NAME", "127.0.0.1")
    else:
        raise SystemExit("portal or player required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}",name):
        raise SystemExit("Invalid host name")
    listener = os.environ.get("MXT_PLAYER_NAME", "127.0.0.1")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}",listener) or (
            kind=="portal" and listener.lower().rstrip(".")==name.lower().rstrip(".")):
        raise SystemExit("Use distinct portal and player hosts")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain("/tls/cert.pem","/tls/key.pem")
    class HTTPSHandler(Handler):
        tls_host = f"{name}:{port}"
        player_url = f"https://{listener}:18084/"
    with SecureServer(("0.0.0.0",port),HTTPSHandler) as server:
        server.context = context
        if kind == "portal":
            server.accounts = accounts
        server.serve_forever()


if __name__ == "__main__":
    main(sys.argv[1])
