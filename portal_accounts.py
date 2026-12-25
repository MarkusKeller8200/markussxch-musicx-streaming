"""Local pilot accounts. Passwords never appear in command arguments."""
from collections import deque
from contextlib import closing
import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
import time


def account_name(value):
    name = value.strip().casefold()
    if len(name) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+", name):
        raise ValueError("E-Mail-Adresse prüfen.")
    return name


def derive(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**15, r=8,
                          p=3, maxmem=64*1024**2, dklen=32)


class Accounts:
    def __init__(self, path):
        self.path = path
        self.sessions = {}
        self.attempts = deque()
        self.guard = threading.Lock()
        self.busy = threading.BoundedSemaphore(2)

    def set_password(self, email, role, password):
        email = account_name(email)
        if role not in ("user", "admin") or not 15 <= len(password) <= 256:
            raise ValueError("Rolle prüfen und 15 bis 256 Zeichen als Passwort verwenden.")
        salt = secrets.token_bytes(16)
        digest = derive(password, salt)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS accounts (
                email TEXT PRIMARY KEY, role TEXT NOT NULL, salt BLOB NOT NULL,
                digest BLOB NOT NULL, enabled INTEGER NOT NULL, revision INTEGER NOT NULL)""")
            db.execute("INSERT OR REPLACE INTO accounts VALUES (?,?,?,?,1,0)",
                       (email, role, salt, digest))

    def change(self, email, role):
        if role not in ("user", "admin", "disabled"):
            raise ValueError("Unbekannte Rolle")
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("UPDATE accounts SET role=?, enabled=?, revision=revision+1 WHERE email=?",
                                (role, int(role != "disabled"), account_name(email)))
            if not result.rowcount:
                raise ValueError("Konto fehlt.")

    def lookup(self, email):
        with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
            return db.execute("SELECT role,salt,digest,revision FROM accounts WHERE email=? AND enabled=1",
                              (email,)).fetchone()

    def login(self, email, password):
        # The pilot only accepts loopback clients. Limit all login attempts together.
        now = time.monotonic()
        with self.guard:
            while self.attempts and now - self.attempts[0] >= 60:
                self.attempts.popleft()
            if len(self.attempts) >= 12 or not self.busy.acquire(False):
                raise BlockingIOError
            self.attempts.append(now)
        try:
            email = account_name(email)
            row = self.lookup(email)
            if len(password) > 256:
                return None
            actual = derive(password, row[1] if row else bytes(16))
            if not row or not hmac.compare_digest(actual, row[2]):
                return None
        finally:
            self.busy.release()
        token = secrets.token_urlsafe(32)
        with self.guard:
            self.sessions = {k:v for k,v in self.sessions.items() if v[0] > now and v[1] != email}
            self.sessions[token] = (now+3600, email, row[0], row[1], row[3])
        return token

    def logout(self, token):
        with self.guard:
            self.sessions.pop(token, None)

    def role(self, token):
        with self.guard:
            entry = self.sessions.get(token)
        if not entry:
            return None
        expires, email, role, salt, revision = entry
        current = self.lookup(email)
        if expires <= time.monotonic() or not current or current[:2] != (role, salt) or current[3] != revision:
            self.logout(token)
            return None
        return role
