"""Local-only first installation. No HTTP setup route and no in-place updates."""
import argparse
import getpass
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import warnings

from portal_accounts import Accounts, account_name, admin_keys


def new_file(path):
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Already configured / Bereits eingerichtet: {path.name}")


def commit_new(candidate, target):
    if os.name == "nt":
        candidate.rename(target)  # Windows rename refuses an existing destination.
    else:
        os.link(candidate, target)


def publish(path, payload):
    # Never replace a file created by another process between the check and commit.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp)/"config"
        candidate.write_bytes(payload)
        candidate.chmod(0o600)
        commit_new(candidate, path)


def media_size(music, emergency=None):
    if not music.is_dir() or music.is_symlink() or (emergency and emergency.parent.is_symlink()):
        raise ValueError("Check directories / Ordner prüfen")
    def size(path):
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError("Invalid media / Mediendatei prüfen")
        with path.open("rb") as stream:
            stream.read(1)
        return path.stat().st_size

    def failed(error):
        raise error

    count = total = 0
    for folder, dirs, files in os.walk(music, onerror=failed):
        if any((Path(folder)/d).is_symlink() for d in dirs):
            raise ValueError("Linked directory / Verknüpfter Ordner")
        for file in files:
            if file.lower().endswith(".mp3"):
                total += size(Path(folder)/file)
                count += 1
    if not count:
        raise ValueError("No MP3 / Keine MP3 gefunden")
    return count, total + (size(emergency) if emergency else 0)


def configure(root, ask=input):
    from publish_plan import keys
    target = root/".env.standalone"
    draft = root/".env.setup-draft"
    new_file(target)
    if draft.is_symlink():
        raise ValueError("Invalid draft / Entwurf prüfen")
    state = json.loads(draft.read_bytes()) if draft.exists() else {}
    if not isinstance(state, dict):
        raise ValueError("Invalid draft / Entwurf prüfen")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        def field(key, prompt, default, pattern):
            previous = state.get(key, default)
            value = ask(f"{prompt} [{previous}] ").strip() or previous
            if not isinstance(value, str) or not re.fullmatch(pattern, value):
                raise ValueError(prompt)
            state[key] = value
            saved = Path(tmp)/"draft"
            saved.write_text(json.dumps(state), encoding="utf8")
            saved.chmod(0o600)
            saved.replace(draft)
            return value

        lang = field("lang", "Sprache / Language", "de", "de|en")
        def tr(de, en):
            return de if lang == "de" else en

        station = field("station", tr("Sender-ID", "Station ID"), "local", r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}")
        music = field("music", tr("MP3-Ordner", "MP3 directory"), "./music", r"(?:\./|/)[\w./ -]+")
        directory = root/music
        if ":" in music or ".." in directory.parts or directory.resolve() == Path(directory.anchor) or directory.resolve() in (root, *root.parents):
            raise ValueError("Select a dedicated music directory / Eigenen Musikordner wählen")
        count, needed = media_size(directory, root/"emergency"/"backup.mp3")
        free = shutil.disk_usage(root).free
        print(tr("Titel, Medienbytes, freie Projektbytes", "Tracks, media bytes, free project bytes"), count, needed, free)
        if free < needed:
            raise ValueError(tr("Platz für eine Medienkopie fehlt", "Insufficient room for a media copy"))
        bitrate = field("bitrate", tr("MP3 in kbit/s", "MP3 kbps")+" (128/192/256/320)", "192", "128|192|256|320")
        mode = field("autodj", tr("Auto-DJ nach Tempo (smart) oder Dateipfad (path)",
                                   "Auto-DJ by tempo (smart) or file path (path)"), "smart", "smart|path")
        print(tr("Lokaler Monitor. Auto-DJ beim Import. Daten in Docker-Volumes.",
                 "Local monitor. Auto-DJ on import. Data in Docker volumes."))
        if ask(tr("Einrichtung speichern? [ja] ", "Save configuration? [yes] ")).strip().lower() != tr("ja", "yes"):
            return False
        candidate = Path(tmp)/"keys"
        keys(candidate)
        payload = candidate.read_bytes() + f"MXT_STATION={station}\nMXT_MUSIC='{music}'\nMXT_BITRATE={bitrate}\nMXT_AUTODJ={mode}\n".encode()
        publish(target, payload)
        draft.unlink(missing_ok=True)
        return True


def first_admin(db, codes, name, password, code):
    new_file(db)
    name = account_name(name)
    factors = admin_keys(codes)
    if name not in factors:
        raise ValueError("Admin-Code fehlt / Missing admin key")
    db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=db.parent) as tmp:
        candidate = Path(tmp)/db.name
        accounts = Accounts(candidate, factors)
        accounts.set_password(name, "admin", password)
        token = accounts.login(name, password, code)
        if not token:
            raise ValueError("Code prüfen / Check code")
        accounts.logout(token)
        commit_new(candidate, db)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--portal", action="store_true")
    mode.add_argument("--check-import", action="store_true")
    args = parser.parse_args()
    if args.check_import:
        count, needed = media_size(Path("/music"))
        jobs = Path("/data")
        with tempfile.TemporaryFile(dir=jobs) as probe:
            probe.write(b"test")
            probe.flush()
        free = shutil.disk_usage(jobs).free
        print("MP3, bytes, free bytes:", count, needed, free)
        if free < needed:
            raise ValueError("Insufficient Docker storage / Docker-Speicher prüfen")
        return
    if args.portal:
        from portal import DB
        new_file(DB)
        warnings.simplefilter("error", getpass.GetPassWarning)
        name = input("Admin E-Mail / Email: ")
        password = getpass.getpass("Passwort / Password (15–256): ")
        if password != getpass.getpass("Wiederholen / Repeat: "):
            raise ValueError("Passwörter unterschiedlich / Password mismatch")
        first_admin(DB, Path("/access/admin-codes.json"), name, password, getpass.getpass("TOTP: "))
    elif not configure(Path(__file__).resolve().parent):
        print("Entwurf gespeichert / Draft saved")
        return
    print("Einrichtung abgeschlossen / Setup complete")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, EOFError, getpass.GetPassWarning) as exc:
        raise SystemExit(str(exc))
