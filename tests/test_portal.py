"""Exercise real HTTP parsing without opening a listening socket."""
import io
import time
import base64
import json
from pathlib import Path
import secrets
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import dashboard
import portal
from portal_accounts import Accounts, admin_keys, totp


class LocalConnection:
    def __init__(self, request):
        self.request = io.BytesIO(request)
        self.output = bytearray()

    def makefile(self, *args, **kwargs):
        return self.request

    def sendall(self, data):
        self.output.extend(data)


class PortalTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.accounts = Accounts(Path(tmp.name)/"accounts.db")
        self.name = "studio@example.test"
        self.password = secrets.token_urlsafe(24)
        self.accounts.set_password(self.name, "user", self.password)
        self.key = secrets.token_bytes(20)
        self.accounts.keys = {self.name:self.key}
        self.server = SimpleNamespace(server_port=portal.PORT, accounts=self.accounts)

    def request(self, path, cookie="", form=None, origin=None, binary=False):
        host = f"127.0.0.1:{portal.PORT}"
        method = "GET" if form is None else "POST"
        data = "" if form is None else urlencode(form)
        headers = [f"{method} {path} HTTP/1.1", f"Host: {host}", f"Cookie: {cookie}"]
        if method == "POST":
            headers.extend(["Origin: "+(origin or "http://"+host),
                            "Content-Type: application/x-www-form-urlencoded",
                            f"Content-Length: {len(data)}"])
        client = LocalConnection(("\r\n".join(headers)+"\r\n\r\n"+data).encode())
        with patch.object(portal.Portal, "log_message"):
            portal.Portal(client, ("127.0.0.1", 45678), self.server)
        return bytes(client.output) if binary else bytes(client.output).decode("utf-8")

    def sign_in(self):
        result = self.request("/login", form=dict(email=self.name, password=self.password, code=totp(self.key, int(time.time())//30)))
        self.assertIn("303 See Other", result)
        self.assertIn("HttpOnly; SameSite=Strict", result)
        return result.split("Set-Cookie: ")[1].split(";")[0]

    def test_private_by_default_and_same_origin(self):
        self.assertIn("Im Studio anmelden", self.request("/"))
        for path in ["/api/status", "/api/library", "/ui.js", "/api/services", dashboard.MOUNT]:
            self.assertIn("401 Unauthorized", self.request(path))
        form = dict(email=self.name, password=self.password)
        self.assertIn("403 Forbidden", self.request("/login", form=form, origin="https://example.test"))
        form["password"] += "x"
        self.assertIn("401 Unauthorized", self.request("/login", form=form))
        self.assertIn("401 Unauthorized", self.request("/api/status", "mxt_pilot=unknown"))

    def test_anonymous_commands_refused(self):
        for path in ("/api/queue", "/api/workspace", "/api/services/player/restart", "/relay", "/adhoc"):
            with self.subTest(path=path):
                self.assertIn("401 Unauthorized", self.request(path, form={}))

    def test_private_live_help(self):
        self.assertIn("401 Unauthorized",self.request("/live"))
        cookie = self.sign_in()
        self.assertGreaterEqual(self.request("/",cookie).count('href="/live"'),2)
        with patch.dict("os.environ",MXT_DJ_PROFILES=""):
            self.assertIn("DJ-Profil",self.request("/live",cookie))
        self.request("/logout",cookie,{},"http://127.0.0.1:18083")
        self.assertIn("401 Unauthorized",self.request("/live",cookie))

    def test_user_and_logout(self):
        cookie = self.sign_in()
        self.assertIn('class="portal-user"', self.request("/", cookie))
        self.assertTrue(self.request("/api/session", cookie).endswith("user"))
        self.assertIn("401 Unauthorized", self.request("/api/session"))
        self.assertIn("403 Forbidden", self.request("/logout", cookie, {}, "http://127.0.0.1:18081"))
        self.assertIn("403 Forbidden", self.request("/api/services?detail=1", cookie))
        for route in [*portal.OPERATIONS, "/api/unknown"]:
            self.assertIn("403 Forbidden", self.request(route, cookie, {}))
        self.assertIn("Max-Age=0", self.request("/logout", cookie, {}))
        self.assertIn("401 Unauthorized", self.request("/api/library", cookie))

    def test_role_revocation_and_password_change(self):
        self.accounts.change(self.name, "admin")
        cookie = self.sign_in()
        with patch.object(dashboard.Monitor, "do_GET", autospec=True) as original:
            self.request("/api/services", cookie)
            original.assert_called_once()
        self.accounts.change(self.name, "user")
        self.accounts.change(self.name, "admin")
        self.assertIn("401 Unauthorized", self.request("/api/services", cookie))
        with patch("time.time", return_value=time.time()+60):
            cookie = self.sign_in()
        self.accounts.change(self.name, "disabled")
        self.assertIn("401 Unauthorized", self.request("/api/services", cookie))
        self.accounts.change(self.name, "user")
        cookie = self.sign_in()
        self.accounts.set_password(self.name, "user", secrets.token_urlsafe(24))
        self.assertIn("401 Unauthorized", self.request("/api/library", cookie))

    def test_expiry_and_throttling(self):
        with patch("portal_accounts.time.monotonic", return_value=1):
            token = self.accounts.login(self.name, self.password)
        self.assertTrue(token)
        with patch("portal_accounts.time.monotonic", return_value=3601):
            self.assertIsNone(self.accounts.role(token))
            with patch("portal_accounts.derive", return_value=bytes(32)):
                for _ in range(12):
                    self.assertIsNone(self.accounts.login(self.name, "invalid"))
                self.assertIn("429 Too Many Requests", self.request("/login", form=dict(email=self.name, password="invalid")))

    def test_totp_vectors_and_key_file(self):
        # Last six digits of the public RFC 6238 Appendix B test vectors.
        self.assertEqual(totp(b"12345678901234567890", 59//30), "287082")
        self.assertEqual(totp(b"12345678901234567890", 1111111109//30), "081804")
        config = self.accounts.path.with_suffix(".json")
        key = base64.b32encode(self.key).decode()
        config.write_text(json.dumps({self.name:key}))
        self.assertEqual(admin_keys(config), self.accounts.keys)
        config.write_text(json.dumps({self.name:key, "other@example.test":key}))
        with self.assertRaises(ValueError):
            admin_keys(config)

    def test_admin_requires_unique_code(self):
        self.accounts.change(self.name, "admin")
        for keys in ({}, {self.name:self.key}):
            self.accounts.keys = keys
            self.assertIsNone(self.accounts.login(self.name, self.password))
        with patch("time.time", return_value=90000):
            cookie = self.sign_in()
            self.assertIn("Konten verwalten", self.request("/", cookie))
            self.assertIn("Konto ändern", self.request("/accounts", cookie))
            other = Accounts(self.accounts.path, self.accounts.keys)
            self.assertIsNone(other.login(self.name,self.password,totp(self.key,3000)))

    def test_account_admin_and_audit(self):
        user = self.sign_in()
        self.assertIn("403 Forbidden", self.request("/accounts", user))
        self.assertIn("403 Forbidden", self.request("/accounts", user, {}))
        self.accounts.change(self.name, "admin")
        target = "new@example.test"
        password = secrets.token_urlsafe(24)
        with patch("time.time", return_value=90000):
            cookie = self.sign_in()
        def change(action, step, email=target):
            with patch("time.time", return_value=step*30):
                return self.request("/accounts", cookie, dict(action=action,email=email,
                                    password=password,code=totp(self.key,step)))
        self.assertIn("400 Bad Request", change("disabled",3001,self.name))
        self.assertIn("303 See Other", change("create",3001))
        token = self.accounts.login(target,password)
        self.assertEqual("user", self.accounts.role(token))
        self.assertIn("400 Bad Request", change("admin",3002))
        self.assertIn("303 See Other", change("disabled",3002))
        self.assertIsNone(self.accounts.role(token))
        password = secrets.token_urlsafe(24)
        self.assertIn("303 See Other", change("reset",3003))
        self.assertIsNone(self.accounts.login(target,password))
        self.assertIn("303 See Other", change("user",3004))
        self.assertTrue(self.accounts.login(target,password))
        view = self.request("/accounts",cookie)
        self.assertIn(target,view)
        self.assertIn("UTC · "+self.name,view)
        self.assertNotIn(password,view)
        self.assertNotIn(totp(self.key,3004),view)
        self.assertIn("401 Unauthorized", change("disabled",3004))
        self.assertEqual(self.accounts.lookup(target)[0],"user")

    def test_dj_instructions_and_approved_selection(self):
        import hashlib
        import adhoc
        from ci_relay import write_clip
        from relay_sequence import BLOCK
        self.accounts.change(self.name,"admin")
        cookie = self.sign_in()
        root = self.accounts.path.parent
        profiles = root/"profiles.json"
        profiles.write_text(json.dumps({self.name:"/studio.mp3"}))
        catalog = root/"approved.json"
        catalog.write_text(json.dumps([dict(name="Radio",url="https://radio.example/live",
                                            until="2099-12-31")]))
        status = root/"adhoc-status.json"
        status.write_text(json.dumps(dict(id="none",label="Bereit",at=time.time(),busy=False)))
        with patch.dict("os.environ",MXT_ADHOC=str(root),MXT_RELAY_FILE=str(catalog),
                        MXT_RELAY_OUT=str(root),MXT_STATUS=str(root/"status.json"),
                        MXT_DJ_PROFILES=str(profiles),MXT_DJ_HOST="studio.example",MXT_DJ_PORT="8091"):
            help_page = self.request("/live",cookie)
            for field in ("Mixxx","VirtualDJ","studio.example","8091","/studio.mp3","source",
                          "Sendepasswort","60 Sekunden","Start Broadcast","Zurück zum Auto-DJ"):
                self.assertIn(field,help_page)
            self.assertNotIn(self.password,help_page)
            page = self.request("/adhoc",cookie)
            key, = adhoc.choices()
            self.assertIn('value="dj"',page)
            self.assertIn('value="'+key+'"',page)
            self.assertIn("https://radio.example/live",page)
            form = dict(session=hashlib.sha256(cookie.split("=",1)[1].encode()).hexdigest(),
                        version="none",action="start",source=key,minutes="15")
            for name,v in (("intro",1),("outro",2)):
                self.assertIn("400 Bad Request",self.request("/adhoc",cookie,form))
                self.assertFalse(adhoc.command().exists())
                write_clip(root/(name+".wav"),bytes([0,v])*(BLOCK//2))
            self.assertIn("303 See Other",self.request("/adhoc",cookie,form))
            self.assertEqual(adhoc.read()["source"],key)

    def test_spontaneous_session(self):
        import hashlib
        from ci_relay import write_clip
        from relay_sequence import BLOCK
        root = self.accounts.path.parent
        self.assertIn("401 Unauthorized",self.request("/api/studio-jingles"))
        self.assertIn("403 Forbidden",self.request("/api/studio-jingles",self.sign_in()))
        self.assertIn("403 Forbidden",self.request("/api/studio-jingles/default/intro.wav",self.sign_in()))
        self.assertIn("401 Unauthorized",self.request("/adhoc"))
        self.assertIn("403 Forbidden",self.request("/adhoc",self.sign_in()))
        self.assertIn("403 Forbidden",self.request("/adhoc/default/intro.wav",self.sign_in()))
        self.accounts.change(self.name,"admin")
        cookie = self.sign_in()
        self.assertIn("404 Not Found",self.request("/adhoc",cookie))
        catalog = root/"approved.json"
        catalog.write_text("[]")
        status = root/"adhoc-status.json"
        status.write_text(json.dumps(dict(id="none",label="Bereit",at=time.time(),busy=False)))
        for k,v in (("a",1),("b",2)):
            write_clip(root/("intro.wav" if k=="a" else "outro.wav"),bytes([0,v])*(BLOCK//2))
        with patch.dict("os.environ",MXT_ADHOC=str(root),MXT_RELAY_FILE=str(catalog),
                        MXT_RELAY_OUT=str(root),MXT_STATUS=str(root/"status.json")):
            self.assertIn('href="/adhoc"',self.request("/",cookie))
            catalog_response = self.request("/api/studio-jingles",cookie)
            self.assertEqual(json.loads(catalog_response.split("\r\n\r\n",1)[1]),
                             [{"id":"default","name":"Hauptordner"}])
            self.assertIn("404 Not Found",self.request("/api/studio-jingles/../intro.wav",cookie))
            for side in ("intro","outro"):
                wav = self.request(f"/api/studio-jingles/default/{side}.wav",cookie,binary=True)
                self.assertIn(b"audio/wav",wav)
                self.assertTrue(wav.split(b"\r\n\r\n",1)[1].startswith(b"RIFF"))
            self.assertIn("Mixxx oder VirtualDJ",self.request("/adhoc",cookie))
            self.assertIn("Jingle-Paar",self.request("/adhoc",cookie))
            for side in ("intro","outro"):
                data = self.request(f"/adhoc/default/{side}.wav",cookie,binary=True)
                self.assertIn(b"audio/wav",data)
                self.assertTrue(data.split(b"\r\n\r\n",1)[1].startswith(b"RIFF"))
            form = dict(session=hashlib.sha256(cookie.split("=",1)[1].encode()).hexdigest(),
                        version="none",action="start",source="dj",minutes="15")
            self.assertIn("403 Forbidden",self.request("/adhoc",cookie,{**form,"session":"invalid"}))
            self.assertIn("400 Bad Request",self.request("/adhoc",cookie,{**form,"source":"https://example.net/"}))
            save = dict(form,action="save",bank="default",duck="18")
            self.assertIn("400 Bad Request",self.request("/adhoc",cookie,dict(save,duck="31")))
            self.assertIn("303 See Other",self.request("/adhoc",cookie,save))
            self.assertFalse((root/"adhoc.json").exists())
            self.assertIn('value="18"',self.request("/adhoc",cookie))
            self.assertIn("303 See Other",self.request("/adhoc",cookie,form))
            self.assertEqual(json.loads((root/"adhoc.json").read_bytes())["duck"],18)
            self.assertIn("409 Conflict",self.request("/adhoc",cookie,form))
            self.assertIn("Zurück zum Auto-DJ",self.request("/adhoc",cookie))
            request = root/"adhoc.json"
            key = json.loads(request.read_bytes())["id"]
            stop = dict(session=form["session"],version=key,action="stop")
            self.assertIn("303 See Other",self.request("/adhoc",cookie,stop))
            self.assertEqual(json.loads(request.read_bytes())["source"],"")

    def test_operator_release_and_withdraw(self):
        from ci_relay import write_clip
        from relay_sequence import BLOCK
        import hashlib
        import re
        folder = self.accounts.path.parent
        root = folder/"relay"
        root.mkdir()
        (root/"clips").mkdir()
        catalog = root/"approved.json"
        output = folder/"schedule.json"
        source = dict(name="<Studio>",url="https://news.radio.example/live",until="2099-12-31")
        catalog.write_text(json.dumps([source]))
        item = dict(id="one",mode="relay",date="",days=[0],start=720,end=725,
                    intro=dict(id="a"*24,ms=100),outro=dict(id="b"*24,ms=100),
                    source=source["name"],url=source["url"],until=source["until"])
        self.assertIn("401 Unauthorized",self.request("/relay"))
        user = self.sign_in()
        self.assertIn("403 Forbidden",self.request("/relay",user))
        self.assertIn("403 Forbidden",self.request("/relay",user,{}))
        self.accounts.change(self.name,"admin")
        cookie = self.sign_in()
        token = cookie.split("=",1)[1]
        with patch.dict("os.environ",MXT_RELAY_OUT="",MXT_RELAY_FILE=str(catalog)):
            self.assertIn("404 Not Found",self.request("/relay",cookie))
        with patch.dict("os.environ",MXT_RELAY_OUT=str(folder),MXT_RELAY_FILE=str(catalog)):
            self.accounts.workspace(token,dict(key="musicx.week.v1",revision=0,value=json.dumps([item])))
            self.assertIn('href="/relay"',self.request("/",cookie))
            html = self.request("/relay",cookie)
            self.assertIn("&lt;Studio&gt;",html)
            self.assertNotIn("<Studio>",html)
            form = dict(session=hashlib.sha256(token.encode()).hexdigest(),action="release",
                        revision="1",version="none")
            self.assertIn("403 Forbidden",self.request("/relay",cookie,{**form,"session":"bad"}))
            self.assertIn("409 Conflict",self.request("/relay",cookie,{**form,"revision":"0"}))
            self.assertIn("400 Bad Request",self.request("/relay",cookie,form))
            self.assertFalse(output.exists())
            for letter in ("a","b"):
                write_clip(root/"clips"/(letter*24+".wav"),letter.encode()*BLOCK)
            self.assertIn("303 See Other",self.request("/relay",cookie,form))
            saved = json.loads(output.read_text())[0]
            self.assertEqual(saved["id"],"one")
            self.assertNotEqual(saved["intro"]["id"],"a"*24)
            self.assertTrue((folder/"clips"/(saved["intro"]["id"]+".wav")).exists())
            self.assertIn("409 Conflict",self.request("/relay",cookie,form))
            catalog.unlink()
            html = self.request("/relay",cookie)
            self.assertIn("Freigabe zurückziehen",html)
            current = re.search(r'name="version" value="([a-f0-9]+)"',html)[1]
            form.update(action="withdraw",version=current)
            self.assertIn("303 See Other",self.request("/relay",cookie,form))
            self.assertFalse(output.exists())
            events = self.accounts.manage(token)[2]
            self.assertTrue(any("Pilotplan freigeben" in row[-1] for row in events))
            self.assertTrue(any("Pilotplan zurückziehen" in row[-1] for row in events))

    def test_relay_source_visibility(self):
        self.assertIn("401 Unauthorized",self.request("/api/relay-sources"))
        with patch.dict("os.environ",MXT_RELAY_FILE=""):
            self.assertTrue(self.request("/api/relay-sources",self.sign_in()).endswith("[]"))
        self.assertFalse(portal.allowed("user","POST","/api/relay-sources"))

    def test_user_matrix(self):
        for path in ["/api/library", "/api/monitor", "/api/probes", "/api/status", "/api/audio/"+"a"*24]:
            self.assertTrue(portal.allowed("user", "GET", path))
        for path in ["/api/imports", "/api/playback/claim", "/api/reviews"]:
            self.assertTrue(portal.allowed("user", "POST", path))
        self.assertFalse(portal.allowed("guest", "GET", "/"))
        self.assertFalse(portal.allowed("user", "DELETE", "/api/library"))

    def test_operational_audit(self):
        import sqlite3
        user = self.sign_in()
        self.assertIn("403 Forbidden", self.request("/api/queue", user, {}))
        self.accounts.change(self.name, "admin")
        cookie = self.sign_in()
        def accepted(handler):
            handler.send_response(202)
            handler.end_headers()
        with patch.object(dashboard.Monitor, "do_POST", accepted):
            result = self.request("/api/queue?private=example", cookie, {"private":"hidden-data"})
            self.assertIn("202 Accepted", result)
        with patch.object(dashboard.Monitor, "do_POST", accepted), \
             patch.object(self.accounts,"finish_operation",side_effect=sqlite3.OperationalError()):
            self.assertIn("202 Accepted", self.request("/api/traffic", cookie, {}))
        with patch.object(self.accounts, "begin_operation", side_effect=sqlite3.OperationalError()), \
             patch.object(dashboard.Monitor, "do_POST") as call:
            self.assertIn("503 Service Unavailable", self.request("/api/traffic", cookie, {}))
            call.assert_not_called()
        self.assertIn("403 Forbidden", self.request("/api/profile/club", cookie, {}))
        view = self.request("/accounts",cookie)
        self.assertIn("Sendepuffer ändern · HTTP 202", view)
        self.assertIn("Programmprofil club · HTTP 403", view)
        self.assertIn("Datenbudget ändern · Ausgang offen", view)
        for value in ("hidden-data", "private=example", cookie, self.password):
            self.assertNotIn(value, view)

    def test_separate_workspaces_and_stale_writes(self):
        token = self.sign_in().split("=",1)[1]
        other = "next@radio.example"
        self.accounts.set_password(other,"user",self.password)
        second = self.accounts.login(other,self.password)
        edit = {"key":"musicx.week","value":"</script>Set A","revision":0}
        self.assertEqual(self.accounts.workspace(token,edit),{"revision":1})
        self.assertEqual(self.accounts.workspace(second)["values"],{})
        with self.assertRaises(RuntimeError):
            self.accounts.workspace(token,edit)
        self.accounts.workspace(second,dict(edit,value="Set B"))
        self.assertEqual(self.accounts.workspace(token)["values"]["musicx.week"],edit["value"])
        html=self.request("/","mxt_pilot="+token)
        self.assertNotIn("</script>Set A",html)
        self.assertNotIn("Set B",html)
        self.assertIn("portalData",html)
        self.assertLess(html.index("/portal.js"),html.index("/ui.js"))
        self.assertIn("403 Forbidden",self.request("/api/workspace","mxt_pilot="+token,{}))
        self.accounts.logout(token)
        with self.assertRaises(PermissionError):
            self.accounts.workspace(token)
