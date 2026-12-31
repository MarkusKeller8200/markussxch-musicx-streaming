"""Offline portal snapshots. Only use trusted snapshots on private encrypted storage."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile

DB = "accounts.sqlite3"
FILES = {DB, "station.json", "logo.jpg"}
VERSION = Path(__file__).with_name("VERSION").read_text(encoding="utf8").strip()


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular file: " + path.name)
    return path


def digest(path):
    with regular(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def readonly(path):
    return closing(sqlite3.connect(regular(path).resolve().as_uri()+"?mode=ro", uri=True, timeout=5))


def inspect_db(path):
    with readonly(path) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        tables = dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name"))
        if "accounts" not in tables:
            raise ValueError("Portal accounts missing")
        db.execute("SELECT email,role,salt,digest,enabled,revision FROM accounts LIMIT 0")
        count = 0
        if "workspaces" in tables:
            for owner, revision, payload in db.execute("SELECT owner,revision,payload FROM workspaces"):
                values = json.loads(payload)
                if not owner or type(revision) is not int or revision < 0 or not isinstance(values, dict):
                    raise ValueError("Invalid workspace")
                if not all(isinstance(v, str) for v in values.values()):
                    raise ValueError("Invalid workspace value")
                count += 1
        return {"schema": hashlib.sha256(json.dumps(tables, sort_keys=True).encode()).hexdigest(),
                "user_version": db.execute("PRAGMA user_version").fetchone()[0], "workspaces": count}


def manifest(root):
    names = {p.name for p in root.iterdir()} - {"manifest.json"}
    if DB not in names or not names <= FILES:
        raise ValueError("Unexpected snapshot contents")
    if "station.json" in names:
        config = regular(root/"station.json")
        if config.stat().st_size > 65536 or not isinstance(json.loads(config.read_bytes()), dict):
            raise ValueError("Invalid station configuration")
    if "logo.jpg" in names and regular(root/"logo.jpg").stat().st_size > 512*1024:
        raise ValueError("Oversized logo")
    return {"format": 1, "version": VERSION, "database": inspect_db(root/DB),
            "files": {name: digest(root/name) for name in sorted(names)}}


def verify(root):
    saved = regular(root/"manifest.json")
    if saved.stat().st_size > 8192:
        raise ValueError("Manifest too large")
    data = json.loads(saved.read_bytes())
    if data != manifest(root):
        raise ValueError("Backup damaged or incompatible. Use the original software version.")
    return {key: data[key] for key in ("version", "database")}


def transfer(source, target, restore=False, station=None):
    source = source.resolve(strict=True)
    target = target.parent.resolve(strict=True)/target.name
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    if target.is_relative_to(source) or (station and target.is_relative_to(station.resolve(strict=True))):
        raise ValueError("Use a separate destination")
    if restore:
        verify(source)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        root = Path(tmp)/"data"
        root.mkdir(mode=0o700)
        if restore:
            for name in FILES | {"manifest.json"}:
                if (source/name).exists():
                    shutil.copyfile(regular(source/name), root/name)
            result = verify(root)
            (root/"manifest.json").unlink()
        else:
            with readonly(source/DB) as src, closing(sqlite3.connect(root/DB)) as dst:
                src.backup(dst)
                dst.execute("PRAGMA journal_mode=DELETE").fetchone()
            settings = station or source
            if not settings.is_dir() or (station and not (settings/"station.json").is_file()):
                raise ValueError("Station configuration missing")
            for name in FILES - {DB}:
                path = settings/name
                if path.is_symlink() or path.exists():
                    shutil.copyfile(regular(path), root/name)
            (root/"manifest.json").write_text(json.dumps(manifest(root)), encoding="utf8")
            result = verify(root)
        for path in root.iterdir():
            path.chmod(0o600)
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
        root.rename(target)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("backup", "verify", "restore"):
        cmd = commands.add_parser(name)
        cmd.add_argument("source", type=Path)
        if name != "verify":
            cmd.add_argument("target", type=Path)
        if name == "backup":
            cmd.add_argument("--station", type=Path)
    args = parser.parse_args()
    try:
        result = verify(args.source) if args.command == "verify" else transfer(
            args.source, args.target, args.command == "restore", getattr(args, "station", None))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
