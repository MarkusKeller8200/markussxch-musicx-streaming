"""Exercise real HTTP parsing without opening a listening socket."""
import io
from pathlib import Path
import secrets
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import dashboard
import portal
from portal_accounts import Accounts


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
        self.server = SimpleNamespace(server_port=portal.PORT, accounts=self.accounts)

    def request(self, path, cookie="", form=None, origin=None):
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
        return bytes(client.output).decode("utf-8")

    def sign_in(self):
        result = self.request("/login", form=dict(email=self.name, password=self.password))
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

    def test_user_and_logout(self):
        cookie = self.sign_in()
        self.assertIn('class="portal-user"', self.request("/", cookie))
        self.assertTrue(self.request("/api/session", cookie).endswith("user"))
        self.assertIn("401 Unauthorized", self.request("/api/session"))
        self.assertIn("403 Forbidden", self.request("/logout", cookie, {}, "http://127.0.0.1:18081"))
        self.assertIn("403 Forbidden", self.request("/api/services?detail=1", cookie))
        for route in ["/api/services/dashboard/restart", "/api/test-channel/start", "/api/test-channel/stop",
                      "/api/traffic", "/api/mix-policy", "/api/profile/club", "/api/unknown"]:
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

    def test_user_matrix(self):
        for path in ["/api/library", "/api/monitor", "/api/probes", "/api/status", "/api/audio/"+"a"*24]:
            self.assertTrue(portal.allowed("user", "GET", path))
        for path in ["/api/imports", "/api/playback/claim", "/api/reviews"]:
            self.assertTrue(portal.allowed("user", "POST", path))
        self.assertFalse(portal.allowed("guest", "GET", "/"))
        self.assertFalse(portal.allowed("user", "DELETE", "/api/library"))
