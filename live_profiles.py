"""Private per-account connection help. Only the sender reads the key digests."""
import getpass
import warnings
from html import escape
import json
import os
from pathlib import Path
import re
import secrets
import time

from radio_files import atomic
from portal_accounts import derive


def enrol(folder, email, name, password=None):
    if password is None:
        password = secrets.token_urlsafe(32)
    if not re.fullmatch(r"[!-~]{24,128}",password):
        raise ValueError("Sendepasswort mit 24 bis 128 sichtbaren ASCII-Zeichen erforderlich.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}",name):
        raise ValueError("Invalid DJ name")
    email = email.strip().casefold()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+",email):
        raise ValueError("Invalid portal login")
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    keys = folder/"sender.json"
    (folder/"portal").mkdir(mode=0o700,exist_ok=True)
    profiles = folder/"portal"/"profiles.json"
    users = json.loads(profiles.read_bytes()) if profiles.exists() else {}
    auth = json.loads(keys.read_bytes()) if keys.exists() else {}
    mount = "/"+name+".mp3"
    if mount in users.values() and users.get(email)!=mount:
        raise ValueError("Mount already assigned")
    auth.pop(users.get(email),None)
    salt = secrets.token_bytes(16)
    auth[mount] = dict(version="scrypt-v1",salt=salt.hex(),digest=derive(password,salt).hex())
    users[email] = mount
    atomic(keys,json.dumps(auth))
    atomic(profiles,json.dumps(users))
    return password


def page(email, status=Path("/state/live.json")):
    host = os.getenv("MXT_DJ_HOST","")
    port = os.getenv("MXT_DJ_PORT","")
    try:
        profiles = json.loads(Path(os.environ["MXT_DJ_PROFILES"]).read_bytes())
        mount = profiles[email]
        if not isinstance(mount,str) or not re.fullmatch(r"/[A-Za-z0-9_-]{1,48}\.mp3",mount):
            raise ValueError
    except (KeyError,TypeError,ValueError,OSError):
        mount = ""
    head = ('<!doctype html><html lang="de-CH"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Live-Eingänge · MusiCXtream</title><link rel="stylesheet" href="/portal.css">'
            '<body class="portal-login dj-page"><main><a href="/#dashboard">← Zurück zum Studio</a>'
            '<h1>Live-Eingänge</h1>')
    if os.getenv("MXT_ADHOC"):
        head += "<p>Die Studioleitung muss zuerst im Live Studio eine DJ-Session starten. Verbinde dich danach innerhalb von 60 Sekunden. Zum Abschluss spielt die Rückkehransage.</p>"
    missing = []
    if not mount:
        missing.append("DJ-Profil (live_profiles.py)")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,253}",host):
        missing.append("Serveradresse (MXT_DJ_HOST)")
    if not re.fullmatch("[0-9]{1,5}",port) or not 1<=int(port)<=65535:
        missing.append("Port (MXT_DJ_PORT)")
    if missing:
        return head+"<p>Bitte die Studioleitung um Einrichtung von "+", ".join(missing)+". Siehe compose.live.yaml und die Anleitung Live-Eingänge.</p></main></body></html>"
    try:
        state = json.loads(status.read_bytes())
        live = state["active"] and 0<=time.time()-state["at"]<6
    except (ValueError,TypeError,KeyError,OSError):
        live = False
    info = "Live-Signal auf Sendung" if live else "Kein bestätigtes Live-Signal"
    groups = [
        ("Mixxx · Einstellungen → Live-Übertragung",[
            ("Typ","Icecast 2"),("Host",host),("Login","source"),("Mount",mount),
            ("Port",port),("Bitrate","192"),("Format","MP3"),("Kanäle","Stereo")]),
        ("VirtualDJ · Settings → Broadcast → Radio Server",[
            ("Protocol","IceCast"),("Server Address",host),("Server Port",port),
            ("Mount Address",mount),("Login","source"),("Encoding","MP3"),("Bitrate","192")])]
    content = head+f'<p><strong>{info}</strong> · <a href="/live">Status aktualisieren</a></p>'
    content += ('<p>Wähle dein Programm. Kopiere jeden Wert einzeln. Verwende dein persönliches '
                'Sendepasswort von der Studioleitung. Dein Portalpasswort bleibt im Portal.</p>')
    content += ('<p>Mixxx · Optionen → Live-Übertragung aktivieren. '
                'VirtualDJ · Start Broadcast nur bei IceCast mit MP3. Dieser Eingang akzeptiert kein OGG.</p>')
    if os.getenv("MXT_ADHOC"):
        content += ('<p>Erst im Live Studio die Session mit Jingle-Paar starten. Dann innerhalb von 60 Sekunden Ton senden. '
                    'Am Ende im Portal «Zurück zum Auto-DJ» wählen und danach im DJ-Programm stoppen.</p>')
    content += '<section class="dj-fields">'
    for title,fields in groups:
        content += f"<details><summary>{title}</summary>"
        for label,value in fields:
            content += f'<label>{label}<input readonly value="{escape(value)}"></label><button type="button">Kopieren</button>'
        content += "</details>"
    return content+"""</section><p>Bitrate in kbit/s, Stereo mit 44,1 kHz. Beschreibung, Genre und Website leer lassen. Öffentliche Verzeichnisse deaktivieren.</p>
<section class="dj-check" aria-labelledby="check-title">
<h2 id="check-title">Hörprobe im Teststudio</h2>
<p>Die Testdatei enthält drei leise Prüftöne. Sie sind für alle Hörer hörbar, sobald du sie sendest. Teste nur im geschlossenen Studio mit Kopfhörern.</p>
<label for="dj-app">DJ-Programm</label>
<select id="dj-app"><option>Mixxx</option><option>VirtualDJ</option></select>
<button id="dj-file" type="button">Testdatei speichern · WAV · 6 Sekunden</button>
<ol><li>Lade die Datei in das gewählte Programm. Lass das Tempo unverändert.</li>
<li>Starte hier die Hörprobe und warte auf die laufende Musik.</li>
<li>Verbinde dein DJ-Programm und spiele die Datei sofort ab. Nach drei Sekunden Stille trennt der Sender die Verbindung. Beende danach die Übertragung. Lass diese Seite geöffnet.</li></ol>
<button id="dj-start" type="button">Hörprobe starten</button>
<p id="dj-result" role="status">Bereit. Die Prüfung hört nur den Hörerstream ab.</p>
</section><h2>Übernahme und Rückgabe</h2>
<ol><li>Teste zuerst im isolierten Studio. Bereite den Ton vor und starte die Übertragung im DJ-Programm. Im normalen Live-Betrieb übernimmt hörbarer Ton automatisch. Im DJ-Session-Modus folgt zuerst die Ansage.</li>
<li>Aktualisiere den Status und kontrolliere den Ton im bisherigen Player mit Kopfhörern. Vermeide Rückkopplungen.</li>
<li>Beende die Übertragung im DJ-Programm. Prüfe, ob das Lied an der pausierten Stelle weiterläuft.</li></ol>
<script src="/live-copy.js"></script></main></body></html>"""


def configure(folder, email, name):
    with warnings.catch_warnings():
        warnings.simplefilter("error",getpass.GetPassWarning)
        password = getpass.getpass("Sendepasswort: ")
        if password != getpass.getpass("Sendepasswort wiederholen: "):
            raise ValueError("Eingaben stimmen nicht überein.")
    enrol(folder,email,name,password)


if __name__=="__main__":
    import sys
    if len(sys.argv)!=4 or not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit("Use an interactive terminal: python live_profiles.py DIRECTORY EMAIL NAME")
    try:
        configure(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
    except (getpass.GetPassWarning,EOFError,ValueError,OSError):
        raise SystemExit("Einrichtung fehlgeschlagen. Terminal, Eingaben und Verzeichnis prüfen.") from None
    print("DJ-Profil eingerichtet.")
