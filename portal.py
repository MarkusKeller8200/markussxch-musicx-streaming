"""Opt-in local portal pilot. Do not expose this HTTP listener externally."""
import argparse
import getpass
from http.cookies import SimpleCookie, CookieError
from http.server import ThreadingHTTPServer
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs

import dashboard
from portal_accounts import Accounts


PORT = 18083
DB = Path.home()/".musicxtream"/"pilot"/"accounts.sqlite3"
USER_READ = frozenset(dashboard.FILES) | {
    dashboard.MOUNT, "/musicx-test.mp3", "/api/status", "/api/test-channel",
    "/api/probes/status", "/api/probes", "/api/mix-policy", "/api/reviews",
    "/api/library", "/api/library/quality", "/api/imports", "/api/monitor",
}
USER_WRITE = {
    "/api/imports", "/api/reviews", "/api/shadow-mix", "/api/test-channel/like",
    "/api/test-channel/dislike", "/api/test-channel/a", "/api/test-channel/b",
    "/api/playback/claim", "/api/playback/take", "/api/playback/watch", "/api/playback/release",
}


def allowed(role, method, path):
    if role == "admin":
        return method in ("GET", "POST")
    if role != "user":
        return False
    if method == "GET":
        return path in USER_READ or bool(re.fullmatch(
            r"/api/(?:(?:cover|audio|lyrics)/[a-f0-9]{24}|library/[a-f0-9]{24}/quality|"
            r"probes/[a-f0-9]{24}/[a-f0-9]{24})", path))
    return method == "POST" and (path in USER_WRITE or bool(re.fullmatch(
        r"/api/library/analyse/(catalog|import)/[a-f0-9]{24}", path)))


class Portal(dashboard.Monitor):
    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def end_headers(self):
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        super().end_headers()

    def redirect(self, token=""):
        self.send_response(303)
        self.send_header("Location", "/#dashboard")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Set-Cookie", f"mxt_pilot={token}; Path=/; HttpOnly; SameSite=Strict; "
                         f"Max-Age={3600 if token else 0}")
        self.end_headers()

    def page(self, html):
        data = html.encode("utf-8")
        self.headers_for("text/html; charset=utf-8", len(data))
        self.wfile.write(data)

    def login_page(self, status=200):
        template = (dashboard.ROOT/"dashboard/login.html").read_text("utf-8")
        message = {401: "Anmeldung fehlgeschlagen. Prüfe E-Mail-Adresse und Passwort.",
                   429: "Zu viele Versuche. Warte eine Minute und versuche es erneut."}.get(status)
        if message:
            template = template.replace("<!-- feedback -->", f'<p role="alert">{message}</p>')
        data = template.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; "
                         "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        if status == 429:
            self.send_header("Retry-After", "60")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def sign_in(self, accounts, previous):
        lengths = self.headers.get_all("Content-Length", [])
        if (self.headers.get_content_type() != "application/x-www-form-urlencoded"
                or self.headers.get("Transfer-Encoding") or len(lengths) != 1
                or not re.fullmatch("[0-9]{1,4}", lengths[0]) or int(lengths[0]) > 4096):
            self.send_error(400)
            return
        try:
            form = parse_qs(self.rfile.read(int(lengths[0])).decode("ascii"),
                            max_num_fields=2, errors="strict")
            token = accounts.login(form["email"][0], form["password"][0])
        except (ValueError, KeyError):
            token = None
        except BlockingIOError:
            self.login_page(429)
            return
        if token:
            accounts.logout(previous)
            self.redirect(token)
        else:
            self.login_page(401)

    def dispatch(self, method):
        self.close_connection = True
        host = f"{dashboard.HOST}:{self.server.server_port}"
        if (self.client_address[0] != dashboard.HOST or self.headers.get_all("Host") != [host]
                or self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")
                or (method == "POST" and self.headers.get_all("Origin") != ["http://"+host])):
            self.send_error(403)
            return
        path = self.path.partition("?")[0]
        if method == "GET" and path == "/login":
            return self.login_page()
        if method == "GET" and path == "/portal.css":
            css = (dashboard.ROOT/"dashboard/portal.css").read_bytes()
            self.headers_for("text/css", len(css))
            self.wfile.write(css)
            return
        try:
            cookies = SimpleCookie(self.headers.get("Cookie", ""))
            token = cookies["mxt_pilot"].value if "mxt_pilot" in cookies else ""
        except CookieError:
            token = ""
        accounts = self.server.accounts
        try:
            if method == "POST" and self.path == "/logout":
                accounts.logout(token)
                return self.redirect()
            if method == "POST" and self.path == "/login":
                return self.sign_in(accounts, token)
            role = accounts.role(token)
        except (sqlite3.Error, OSError):
            self.send_error(503)
            return
        if not role:
            if method == "GET" and path == "/":
                return self.login_page()
            self.send_error(401)
            return
        if method == "GET" and path == "/api/session":
            body = role.encode("ascii")
            self.headers_for("text/plain", len(body))
            self.wfile.write(body)
            return
        if method == "GET" and path == "/portal.js":
            body = (dashboard.ROOT/"dashboard/portal.js").read_bytes()
            self.headers_for("text/javascript", len(body))
            self.wfile.write(body)
            return
        if not allowed(role, method, path):
            self.send_error(403)
            return
        if method == "GET" and path == "/":
            template = (dashboard.ROOT/"dashboard/index.html").read_text("utf-8")
            label = "Admin" if role == "admin" else "Benutzer"
            template = template.replace("</head>", '<link rel="stylesheet" href="/portal.css"></head>')
            template = template.replace("</head>", '<script defer src="/portal.js"></script></head>')
            template = template.replace("<body>", f'<body class="portal-{role}">')
            template = template.replace("</nav>", '</nav><form class="signout" method="post" '
                                        f'action="/logout"><button>{label} · Abmelden</button></form>')
            return self.page(dashboard.build_info.render(template))
        if method == "GET":
            return super().do_GET()
        return super().do_POST()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve")
    for name in ("password", "role"):
        sub = commands.add_parser(name)
        sub.add_argument("email")
        sub.add_argument("role", choices=["admin", "user"] + (["disabled"] if name == "role" else []))
    args = parser.parse_args()
    accounts = Accounts(DB)
    if args.command == "serve":
        if not DB.is_file():
            parser.error("Zuerst ein Konto mit dem Befehl password anlegen.")
        with ThreadingHTTPServer((dashboard.HOST, PORT), Portal) as server:
            server.accounts = accounts
            print(f"Lokaler Test: http://{dashboard.HOST}:{PORT}/", flush=True)
            server.serve_forever()
        return
    try:
        if args.command == "role":
            accounts.change(args.email, args.role)
        else:
            password = getpass.getpass("Neues Passwort: ")
            if password != getpass.getpass("Passwort wiederholen: "):
                parser.error("Passwörter stimmen nicht überein.")
            accounts.set_password(args.email, args.role, password)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
