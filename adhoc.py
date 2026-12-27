"""Opt-in local pilot. One short-lived admin command per live session."""
from datetime import datetime, timedelta
from hashlib import sha256
from html import escape
import io
import json
import wave
import os
from pathlib import Path
import secrets
import sqlite3
import threading
import time
from zoneinfo import ZoneInfo

from radio_files import atomic
from relay_dispatch import WavClips, rules_of
from relay_plan import window
from relay_sequence import RATE
from relay_sources import approved

lock = threading.Lock()
DIRECT = "dj"
LIMITS = (15,30,60,90,120,180,240)


def preferences():
    return command().with_name("jingle-defaults.json")


def setting(bank,duck):
    if not isinstance(bank,str) or type(duck) is not int or not 0<=duck<=30:
        raise ValueError("invalid jingle settings")
    return dict(bank=bank,duck=duck)


def defaults():
    try:
        data = json.loads(preferences().read_bytes())
        return setting(data["bank"],data["duck"])
    except FileNotFoundError:
        return setting("default",12)


def command():
    return Path(os.environ["MXT_RELAY_OUT"])/"adhoc.json"


def read():
    try:
        return json.loads(command().read_bytes())
    except FileNotFoundError:
        return {"id":"none","source":""}


def choices():
    today = datetime.now(ZoneInfo("Europe/Zurich")).date().isoformat()
    return {sha256(json.dumps(r,sort_keys=True).encode()).hexdigest():r
            for r in approved() if r["until"]>=today}


def banks(folder=None):
    root = Path(folder if folder is not None else os.environ["MXT_ADHOC"]).resolve(strict=True)
    result = {}
    for folder in [root]+sorted(root.iterdir()):
        if folder.is_symlink() or not folder.is_dir() or folder.resolve()!=folder:
            continue
        if all((folder/name).is_file() and not (folder/name).is_symlink()
               for name in ("intro.wav","outro.wav")):
            key = "default" if folder==root else sha256(folder.name.encode()).hexdigest()
            result[key] = folder
    return result


def jingles(bank="default",root=None):
    folder = banks(root)[bank]
    intro,outro = WavClips(folder).announcements()
    if intro==outro:
        raise ValueError("duplicate audio")
    return intro,outro


def check(row, seconds, now):
    if row["minutes"] not in LIMITS or not row["source"]:
        raise ValueError("invalid command")
    zone = ZoneInfo("Europe/Zurich")
    day = datetime.fromtimestamp(now,zone).date()
    finish = now+seconds
    if row["source"]!=DIRECT:
        source = choices()[row["source"]]
        if datetime.fromtimestamp(finish,zone).date().isoformat()>source["until"]:
            raise ValueError("approval expires")
    schedule = command().with_name("schedule.json")
    if schedule.exists():
        if schedule.stat().st_size>1048576:
            raise ValueError("invalid plan")
        rules = rules_of({"values":{"musicx.week.v1":schedule.read_text("utf8")}})
        for rule in rules:
            for delta in (-1,0,1,2):
                span = window(rule,day+timedelta(days=delta),zone)
                if span and span[0]<finish and span[3]>now:
                    raise ValueError("reserved")


def validate(row):
    setting(row.get("bank","default"),row.get("duck",12))
    intro,outro = jingles(row.get("bank","default"))
    check(row,60+row["minutes"]*60+(len(intro)+len(outro))/(4*RATE),time.time())
    return intro,outro


def info():
    try:
        state = json.loads((Path(os.environ["MXT_STATUS"]).parent/"adhoc-status.json").read_bytes())
        if 0<=time.time()-state["at"]<8:
            return state
    except (ValueError,KeyError,TypeError,OSError):
        pass
    return None


def preview_list(handler,root):
    try:
        items = [{"id":key,"name":"Hauptordner" if key=="default" else path.name}
                 for key,path in banks(root).items()]
    except (OSError,ValueError,RuntimeError):
        items = []
    body = json.dumps(items).encode()
    handler.headers_for("application/json",len(body))
    handler.wfile.write(body)


def listen(handler,bank,side,root=None):
    if root is None and not os.getenv("MXT_ADHOC"):
        return handler.send_error(404)
    try:
        raw = jingles(bank,root)[0 if side=="intro" else 1]
    except (ValueError,OSError,KeyError):
        return handler.send_error(404)
    with io.BytesIO() as buffer:
        with wave.open(buffer,"wb") as wav:
            wav.setparams((2,2,RATE,0,"NONE",""))
            wav.writeframes(raw)
        handler.headers_for("audio/wav",buffer.tell())
        handler.wfile.write(buffer.getvalue())


def handle(handler,token,marker,method):
    if not os.getenv("MXT_ADHOC"):
        return handler.send_error(404)
    accounts = handler.server.accounts
    try:
        if accounts.role(token)!="admin":
            return handler.send_error(403)
        if method=="GET":
            current = read()
            state = info()
            status = escape(state["label"]) if state else "Sender nicht bereit"
            fields = (f'<input type="hidden" name="session" value="{marker}">'
                      f'<input type="hidden" name="version" value="{escape(current["id"])}">')
            stopping = current["source"] and (not state or state["id"]!=current["id"] or state["busy"])
            options = "".join(f'<option value="{key}">{escape(s["name"])} · {escape(s["url"])}</option>'
                              for key,s in choices().items()) if not stopping else ""
            times = "".join(f'<option value="{n}">{n} Minuten</option>' for n in LIMITS)
            media = ""
            if stopping:
                controls = '<button name="action" value="stop">Zurück zum Auto-DJ</button>'
            else:
                saved = defaults()
                folders = banks()
                pairs = ""
                for key,path in folders.items():
                    selected = ' selected' if key==saved["bank"] else ''
                    name = "Hauptordner" if key=="default" else path.name
                    media += (f'<details><summary>{escape(name)}</summary>'
                              f'<p>Start</p><audio controls preload="none" src="/adhoc/{key}/intro.wav"></audio>'
                              f'<p>Rückkehr</p><audio controls preload="none" src="/adhoc/{key}/outro.wav"></audio></details>')
                    pairs += f'<option value="{key}"{selected}>{escape(name)}</option>'
                if pairs and saved["bank"] not in folders:
                    pairs = '<option value="" selected disabled>Bitte Jingle-Paar wählen</option>'+pairs
                if media:
                    media = f'<h2>Jingles vorhören</h2><p>Nur hier im Browser. Die Sendung läuft unverändert weiter.</p>{media}'
                disabled = " disabled" if not state or state["busy"] or not pairs else ""
                if not pairs:
                    pairs = '<option>intro.wav und outro.wav im Jingle-Ordner ablegen</option>'
                controls = (f'<label>Quelle<select name="source"><option value="dj">Mixxx oder VirtualDJ</option>{options}</select></label>'
                            f'<label>Jingle-Paar<select name="bank" required>{pairs}</select></label>'
                            f'<label>Musikabsenkung in dB<input name="duck" type="number" min="0" max="30" step="1" required value="{saved["duck"]}"></label>'
                            '<p>0 dB lässt die Musik unverändert. Höhere Werte machen sie während der Ansagen leiser.</p>'
                            '<button name="action" value="save">Paar und Absenkung als Standard speichern</button>'
                            f'<label>Maximale Live-Zeit<select name="minutes">{times}</select></label>'
                            f'<button name="action" value="start"{disabled}>DJ-Session starten</button>')
            return handler.page('<!doctype html><html lang="de-CH"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<link rel="stylesheet" href="/portal.css"><title>DJ-Session</title>'
                '<body class="portal-login accounts portal-admin"><main><a href="/#studio">← Live Studio</a>'
                '<h1>Spontane DJ-Session</h1><p>Nur für den lokalen Pilotbetrieb. Kein Kalendereintrag.</p>'
                f'<p role="status"><strong>{status}</strong> · <a href="/adhoc">Aktualisieren</a></p>'
                f'<form method="post">{fields}{controls}</form>{media}'
                '<p>Bei Mixxx oder VirtualDJ zuerst hier starten. Verbinde danach dein DJ-Programm innerhalb von 60 Sekunden und spiele Ton ab.</p>'
                '<p>Der Sender wartet auf Ton. Dann folgen Ansage, Live-Ton und Rückkehransage. '
                'Das Schliessen dieser Seite beendet die Session nicht.</p><a href="/live">DJ-Verbindung einrichten</a></main></body></html>')
        form = handler.read_form(max_fields=7)
        if form.get("session")!=marker:
            return handler.send_error(403)
        with lock:
            current = read()
            if current["id"]!=form["version"]:
                return handler.send_error(409)
            row = dict(id=secrets.token_hex(16),source="",at=time.time())
            target = command()
            if form["action"] in ("save","start"):
                saved = defaults()
                row.update(setting(form.get("bank",saved["bank"]),int(form.get("duck",saved["duck"]))))
            if form["action"]=="save":
                jingles(row["bank"])
                row = setting(row["bank"],row["duck"])
                target = preferences()
                action = "Jingle-Standard speichern"
            elif form["action"]=="start":
                state = info()
                if not state or state["busy"] or state["id"]!=current["id"]:
                    return handler.send_error(409)
                row.update(source=form["source"],minutes=int(form["minutes"]))
                validate(row)
                action = "DJ-Session starten"
            elif form["action"]=="stop":
                action = "DJ-Session beenden"
            else:
                return handler.send_error(400)
            record = accounts.begin_operation(token,action)
            status = 503
            try:
                atomic(target,json.dumps(row))
                status = 303
            finally:
                accounts.finish_operation(record,action,status)
        handler.send_response(303)
        handler.send_header("Location","/adhoc")
        handler.send_header("Cache-Control","no-store")
        handler.end_headers()
    except PermissionError:
        return handler.send_error(403)
    except (TypeError,KeyError,ValueError,OverflowError,RecursionError,FileNotFoundError):
        return handler.send_error(400,explain="Quelle, Jingles und reservierte Sendezeiten pruefen.")
    except (OSError,sqlite3.Error):
        return handler.send_error(503)
