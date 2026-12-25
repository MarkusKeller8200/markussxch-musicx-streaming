"""Local pilot accounts. Passwords never appear in command arguments."""
from collections import deque
from contextlib import closing
import base64
import hashlib
import json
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


def admin_keys(path):
    """Only the local operator supplies the key file, never the HTTP client."""
    if not path:
        return {}
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
        keys = {account_name(name):base64.b32decode(secret.upper())
                for name, secret in values.items()}
        if (any(len(key) < 20 for key in keys.values()) or len(keys) != len(values)
                or len(set(keys.values())) != len(keys)):
            raise ValueError
        return keys
    except (AttributeError, TypeError, OSError, ValueError):
        raise ValueError("Datei für Admin-Codes prüfen.") from None


def totp(key, counter):
    # RFC 6238, SHA-1, 30 seconds, six decimal digits.
    mac = hmac.digest(key, counter.to_bytes(8, "big"), "sha1")
    offset = mac[-1] & 15
    number = int.from_bytes(mac[offset:offset+4], "big") & 0x7fffffff
    return f"{number % 1000000:06d}"


class Accounts:
    def __init__(self, path, keys=None):
        self.keys = keys or {}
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

    def consume(self, db, email, code):
        key = self.keys.get(email)
        if not key or not re.fullmatch("[0-9]{6}", code):
            return False
        now = int(time.time()) // 30
        for counter in (now, now-1, now+1):
            if hmac.compare_digest(totp(key, counter), code):
                db.execute("CREATE TABLE IF NOT EXISTS used_codes (email TEXT PRIMARY KEY, step INTEGER)")
                return bool(db.execute(
                    "INSERT INTO used_codes VALUES (?,?) ON CONFLICT(email) DO UPDATE "
                    "SET step=excluded.step WHERE step < excluded.step", (email, counter)).rowcount)
        return False

    def login(self, email, password, code=""):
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
            if row[0] == "admin":
                with closing(sqlite3.connect(self.path)) as db, db:
                    if not self.consume(db, email, code):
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

    def identity(self, token):
        with self.guard:
            entry = self.sessions.get(token)
        if not entry:
            return None
        expires, email, role, salt, revision = entry
        current = self.lookup(email)
        if expires <= time.monotonic() or not current or current[:2] != (role, salt) or current[3] != revision:
            self.logout(token)
            return None
        return email, role

    def role(self, token):
        identity = self.identity(token)
        return identity[1] if identity else None

    @staticmethod
    def ensure_audit(db):
        db.execute("""CREATE TABLE IF NOT EXISTS audit (
            stamp TEXT DEFAULT CURRENT_TIMESTAMP, actor TEXT, action TEXT, target TEXT)""")

    def begin_operation(self, token, operation):
        """Record the attempt before delegating any privileged write."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            identity = self.identity(token)
            if not identity or identity[1] != "admin":
                raise PermissionError
            self.ensure_audit(db)
            return db.execute("INSERT INTO audit(actor,action,target) VALUES (?,'operation',?)",
                              (identity[0], operation+" · Ausgang offen")).lastrowid

    def finish_operation(self, row, operation, status):
        with closing(sqlite3.connect(self.path)) as db, db:
            result = "HTTP "+str(int(status)) if status else "ohne Antwort"
            db.execute("UPDATE audit SET target=? WHERE rowid=? AND action='operation'",
                       (operation+" · "+result, row))

    def manage(self, token, action="", target="", password="", code=""):
        """Recheck the operator and commit the change and its audit entry together."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE" if action else "BEGIN")
            identity = self.identity(token)
            if not identity or identity[1] != "admin":
                raise PermissionError
            actor = identity[0]
            self.ensure_audit(db)
            if action:
                target = account_name(target)
                if target == actor or action not in ("create", "reset", "admin", "user", "disabled"):
                    raise ValueError("Eigenes Konto oder ungültige Aktion.")
                row = db.execute("SELECT role FROM accounts WHERE email=?", (target,)).fetchone()
                if bool(row) == (action == "create"):
                    raise ValueError("Konto existiert bereits oder fehlt.")
                if action == "admin" and target not in self.keys:
                    raise ValueError("Für dieses Konto fehlt der zweite Faktor.")
                if action in ("create", "reset") and not 15 <= len(password) <= 256:
                    raise ValueError("Passwort mit 15 bis 256 Zeichen wählen.")
                if not self.consume(db, actor, code):
                    # Invalidate the admin session after a failed step-up.
                    self.logout(token)
                    raise PermissionError
                if action in ("create", "reset"):
                    salt = secrets.token_bytes(16)
                    digest = derive(password, salt)
                    if action == "create":
                        db.execute("INSERT INTO accounts VALUES (?,'user',?,?,1,0)", (target,salt,digest))
                    else:
                        db.execute("UPDATE accounts SET salt=?, digest=?, revision=revision+1 WHERE email=?",
                                   (salt,digest,target))
                else:
                    db.execute("UPDATE accounts SET role=?, enabled=?, revision=revision+1 WHERE email=?",
                               (action,int(action != "disabled"),target))
                db.execute("INSERT INTO audit(actor,action,target) VALUES (?,?,?)", (actor,action,target))
            members = db.execute("SELECT email,role FROM accounts ORDER BY email").fetchall()
            events = db.execute("SELECT stamp,actor,action,target FROM audit ORDER BY rowid DESC LIMIT 30").fetchall()
            return actor, members, events

    def workspace(self, token, change=None):
        """One namespace per authenticated owner, with optimistic tab conflict detection."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            identity = self.identity(token)
            if not identity:
                raise PermissionError
            owner = identity[0]
            db.execute("""CREATE TABLE IF NOT EXISTS workspaces (
                owner TEXT PRIMARY KEY, revision INTEGER NOT NULL, payload TEXT NOT NULL)""")
            row = db.execute("SELECT revision,payload FROM workspaces WHERE owner=?", (owner,)).fetchone()
            revision, data = (row[0],json.loads(row[1])) if row else (0,{})
            if change is None:
                return {"revision":revision,"values":data}
            if not isinstance(change,dict) or set(change)!={"revision","key","value"}:
                raise ValueError()
            key,value = change["key"], change["value"]
            if not isinstance(key,str) or not 1 <= len(key) <= 512 or not isinstance(value,(str,type(None))):
                raise ValueError()
            if type(change["revision"]) is not int or change["revision"] != revision:
                raise RuntimeError("revision")
            if value is None:
                data.pop(key,None)
            else:
                data[key] = value
            payload = json.dumps(data, ensure_ascii=False)
            if len(data)>5000 or len(payload.encode())>8*1024*1024:
                raise ValueError()
            db.execute("INSERT OR REPLACE INTO workspaces VALUES (?,?,?)",(owner,revision+1,payload))
            return {"revision":revision+1}
