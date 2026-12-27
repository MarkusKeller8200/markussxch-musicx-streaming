"""Opt-in local portal pilot. Do not expose this HTTP listener externally."""
import argparse
import getpass
import json
import hashlib
from html import escape
from http.cookies import SimpleCookie, CookieError
from http.server import ThreadingHTTPServer
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs

import dashboard
import live_profiles
import os
import relay_admin
from portal_accounts import Accounts, admin_keys


PORT = 18083
DB = Path.home()/".musicxtream"/"pilot"/"accounts.sqlite3"
USER_READ = frozenset(dashboard.FILES) | {
    dashboard.MOUNT, "/api/relay-sources", "/musicx-test.mp3", "/api/status", "/api/test-channel",
    "/api/probes/status", "/api/probes", "/api/mix-policy", "/api/reviews",
    "/api/library", "/api/library/quality", "/api/imports", "/api/monitor",
}
USER_WRITE = {
    "/api/imports", "/api/reviews", "/api/shadow-mix", "/api/test-channel/like",
    "/api/test-channel/dislike", "/api/test-channel/a", "/api/test-channel/b",
    "/api/playback/claim", "/api/playback/take", "/api/playback/watch", "/api/playback/release",
}


OPERATIONS = {
    "/api/services/dashboard/restart":"Dashboard neu starten",
    "/api/services/player/restart":"Player neu starten",
    "/api/test-channel/start":"Testkanal starten",
    "/api/test-channel/recover":"Testkanal wiederherstellen",
    "/api/test-channel/stop":"Testkanal stoppen",
    "/api/probes/resume":"Messung fortsetzen",
    "/api/traffic":"Datenbudget ändern",
    "/api/mix-policy":"Mixregeln ändern",
    "/api/queue":"Sendepuffer ändern",
    **{"/api/profile/"+mode:"Programmprofil "+mode for mode in ("auto","day","soft","club")},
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
    def preview_root(self):
        return os.getenv('MXT_ADHOC')

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def log_request(self, code="-", size="-"):
        self.log_message("Portal HTTP %s", code)

    def send_response(self, code, message=None):
        self.response_status = code
        super().send_response(code, message)

    def end_headers(self):
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        super().end_headers()

    def redirect(self, token=""):
        self.send_response(303)
        self.send_header("Location", "/#dashboard")
        self.send_header("Cache-Control", "no-store")
        name = "__Host-mxt" if dashboard.secure(self) else "mxt_pilot"
        flags = "Secure; " if dashboard.secure(self) else ""
        self.send_header("Set-Cookie", f"{name}={token}; Path=/; HttpOnly; SameSite=Strict; {flags}"
                         f"Max-Age={3600 if token else 0}")
        self.end_headers()

    def page(self, html):
        data = html.encode("utf-8")
        self.headers_for("text/html; charset=utf-8", len(data))
        self.wfile.write(data)

    def login_page(self, status=200):
        template = (dashboard.ROOT/"dashboard/login.html").read_text("utf-8")
        if dashboard.secure(self):
            template = template.replace("http://127.0.0.1:18082/",self.player_url)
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

    def read_form(self, max_fields=6):
        lengths = self.headers.get_all("Content-Length", [])
        if (self.headers.get_content_type() != "application/x-www-form-urlencoded"
                or self.headers.get("Transfer-Encoding") or len(lengths) != 1
                or not re.fullmatch("[0-9]{1,4}", lengths[0]) or int(lengths[0]) > 4096):
            raise ValueError("Ungültiges Formular.")
        fields = parse_qs(self.rfile.read(int(lengths[0])).decode("ascii"),
                          max_num_fields=max_fields, errors="strict")
        if any(len(values) != 1 for values in fields.values()):
            raise ValueError("Doppelte Angabe.")
        return {k:v[0] for k,v in fields.items()}

    def sign_in(self, accounts, previous):
        try:
            form = self.read_form()
            token = accounts.login(form["email"], form["password"], form.get("code", ""))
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

    def account_page(self, token, method):
        accounts = self.server.accounts
        labels = {"operation":"Betrieb", "create":"Konto anlegen", "reset":"Passwort zurücksetzen", "user":"Benutzer",
                  "admin":"Admin", "disabled":"Gesperrt"}
        try:
            if method == "POST":
                form = self.read_form()
                accounts.manage(token, form["action"], form["email"], form.get("password",""), form["code"])
                self.send_response(303)
                self.send_header("Location", "/accounts")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            actor, members, events = accounts.manage(token)
        except PermissionError:
            return self.login_page(401)
        except (ValueError, KeyError):
            return self.send_error(400, explain="Konto, Rolle, Passwort oder Einrichtung des zweiten Faktors pruefen")
        except (OSError, sqlite3.Error):
            return self.send_error(503)
        rows = "".join(f"<tr><td>{escape(email)}</td><td>{labels[role]}</td></tr>" for email,role in members)
        options = "".join(f'<option value="{escape(email)}"></option>' for email,_ in members if email != actor)
        log = "".join(f"<li>{escape(stamp)} UTC · {escape(who)} · {labels[action]} · {escape(target)}</li>"
                      for stamp,who,action,target in events)
        self.page(f"""<!doctype html><html lang="de-CH"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Konten · MusiCXtream</title><link rel="stylesheet" href="/portal.css"></head>
<body class="portal-login accounts portal-admin"><main>
<a href="/#admin">← Zurück zum Studio</a><h1>Konten verwalten</h1>
<table><thead><tr><th>E-Mail-Adresse</th><th>Rolle</th></tr></thead><tbody>{rows}</tbody></table>
<h2>Konto ändern</h2><form method="post" action="/accounts" autocomplete="off">
<label>E-Mail-Adresse<input required type="email" name="email" list="members" maxlength="254"></label>
<datalist id="members">{options}</datalist>
<label>Aktion<select required name="action">
<option value="">Bitte wählen</option><option value="create">Benutzer anlegen</option>
<option value="reset">Passwort zurücksetzen</option><option value="user">Als Benutzer freischalten</option>
<option value="admin">Zum Admin machen</option><option value="disabled">Konto sperren</option></select></label>
<label>Neues Passwort · nur beim Anlegen oder Zurücksetzen
<input type="password" autocomplete="new-password" name="password" minlength="15" maxlength="256"></label>
<label>Neuer Code deiner Authenticator-App
<input required name="code" autocomplete="one-time-code" inputmode="numeric" pattern="[0-9]{{6}}"></label>
<p>Jeder Code gilt einmal. Warte nach der Anmeldung auf den nächsten Code.</p>
<button>Änderung speichern</button></form>
<h2>Letzte Konto- und Betriebsaktionen</h2><ol>{log or "<li>Noch keine Änderungen</li>"}</ol>
<form method="post" action="/logout"><button>Abmelden</button></form>
<script defer src="/portal.js"></script></main></body></html>""")

    def dispatch(self, method):
        self.close_connection = True
        host = dashboard.request_host(self)
        if (not dashboard.local_or_tls(self) or self.headers.get_all("Host") != [host]
                or self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")
                or (method == "POST" and self.headers.get_all("Origin") != [dashboard.request_origin(self)])):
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
            name = "__Host-mxt" if dashboard.secure(self) else "mxt_pilot"
            token = cookies[name].value if name in cookies else ""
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
        if method == "GET" and path == "/live":
            identity = accounts.identity(token)
            if not identity:
                return self.send_error(401)
            return self.page(live_profiles.page(identity[0]))
        if method == "GET" and path == "/live-copy.js":
            body = (dashboard.ROOT/"dashboard/live-copy.js").read_bytes()
            self.headers_for("text/javascript",len(body))
            self.wfile.write(body)
            return
        marker = hashlib.sha256(token.encode()).hexdigest()
        if method == "POST" and path == "/api/workspace":
            if self.headers.get_all("X-MusiCX-Session") != [marker]:
                return self.send_error(403)
            try:
                lengths = self.headers.get_all("Content-Length",[])
                if (len(lengths)!=1 or "Transfer-Encoding" in self.headers
                        or self.headers.get_content_type()!="application/json"
                        or not 0<int(lengths[0])<=9*1024*1024):
                    raise ValueError
                change = json.loads(self.rfile.read(int(lengths[0])))
                if not isinstance(change,dict):
                    raise ValueError
                body = json.dumps(accounts.workspace(token,change)).encode()
            except PermissionError:
                return self.send_error(401)
            except RecursionError:
                return self.send_error(400)
            except RuntimeError:
                return self.send_error(409)
            except (ValueError,TypeError):
                return self.send_error(400)
            except (sqlite3.Error,OSError):
                return self.send_error(503)
            self.headers_for("application/json",len(body))
            self.wfile.write(body)
            return
        if method == "GET" and path == "/api/session":
            if self.headers.get("X-MusiCX-Session", marker) != marker:
                return self.send_error(401)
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
        if method == "GET" and path in ("/ui.js","/monitor.js"):
            code = (dashboard.ROOT/dashboard.FILES[path][0]).read_text("utf-8")
            body = code.replace("localStorage.", "window.portalStorage.").encode()
            self.headers_for("text/javascript",len(body))
            self.wfile.write(body)
            return
        clip = re.fullmatch(r"/adhoc/(default|[a-f0-9]{64})/(intro|outro)\.wav",path)
        if clip and method=="GET":
            import adhoc
            return adhoc.listen(self,*clip.groups())
        if path == "/adhoc":
            import adhoc
            return adhoc.handle(self,token,marker,method)
        if path == "/relay":
            return relay_admin.handle(self,token,marker,method)
        if path == "/accounts":
            return self.account_page(token, method)
        if method == "GET" and path == "/":
            template = (dashboard.ROOT/"dashboard/index.html").read_text("utf-8")
            label = "Admin" if role == "admin" else "Benutzer"
            template = template.replace("</head>", '<link rel="stylesheet" href="/portal.css"></head>')
            try:
                snapshot = json.dumps(accounts.workspace(token)).replace("<","\\u003c")
            except PermissionError:
                return self.send_error(401)
            except (sqlite3.Error,OSError):
                return self.send_error(503)
            template = template.replace('<script src="/ui.js"', '<script defer src="/portal.js"></script><script src="/ui.js"')
            template = template.replace("</head>", f'<script type="application/json" id="portalData" data-session="{marker}">{snapshot}</script></head>')
            template = template.replace("<body>", f'<body class="portal-{role}">')
            template = template.replace("</nav>", '<a href="/live">Live-Eingänge</a></nav>')
            template = template.replace('<details data-help="library">', '<details data-help="dashboard info"><summary>Live-Eingänge</summary><a href="/live">Mixxx oder VirtualDJ verbinden</a></details><details data-help="library">',1)
            if role == "admin":
                if os.getenv("MXT_ADHOC") and relay_admin.destination():
                    template = template.replace('<h2><i data-icon="radio" aria-hidden="true"></i>Sendervergleich</h2>',
                        '<p><a href="/adhoc">Spontane DJ-Session starten oder beenden →</a></p>'
                        '<h2><i data-icon="radio" aria-hidden="true"></i>Sendervergleich</h2>')
                if relay_admin.destination():
                    template = template.replace("</nav>", '<a href="/relay">Pilotplan freigeben</a></nav>')
                template = template.replace("</nav>", '<a href="/accounts">Konten verwalten</a></nav>')
            template = template.replace("</nav>", '</nav><form class="signout" method="post" '
                                        f'action="/logout"><button>{label} · Abmelden</button></form>')
            return self.page(dashboard.build_info.render(template))
        if method == "GET":
            return super().do_GET()
        if role != "admin" or allowed("user", method, path):
            return super().do_POST()
        operation = OPERATIONS.get(path, "Sonstige Admin-Anfrage")
        try:
            row = accounts.begin_operation(token, operation)
        except PermissionError:
            return self.send_error(403)
        except (OSError, sqlite3.Error):
            return self.send_error(503)
        self.response_status = None
        try:
            return super().do_POST()
        finally:
            try:
                accounts.finish_operation(row, operation, self.response_status)
            except (OSError, sqlite3.Error):
                # Never retry a command when only its result could not be recorded.
                self.log_error("Betriebsprotokoll unvollständig, Eintrag %d", row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve").add_argument("--totp-file", type=Path,
        help="Lokale Datei mit den persönlichen Admin-Schlüsseln ausserhalb des Projekts")
    for name in ("password", "role"):
        sub = commands.add_parser(name)
        sub.add_argument("email")
        sub.add_argument("role", choices=["admin", "user"] + (["disabled"] if name == "role" else []))
    args = parser.parse_args()
    accounts = Accounts(DB)
    if args.command == "serve":
        try:
            if args.totp_file and args.totp_file.resolve().is_relative_to(dashboard.ROOT.resolve()):
                parser.error("Die Schlüsseldatei muss ausserhalb des Projektordners liegen.")
            accounts.keys = admin_keys(args.totp_file)
        except ValueError as error:
            parser.error(str(error))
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
