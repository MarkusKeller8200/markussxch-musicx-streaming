"""Opt-in local pilot. One short-lived admin command per live session."""
from datetime import datetime, timedelta
from hashlib import sha256
from html import escape
import json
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


def banks():
    root = Path(os.environ["MXT_ADHOC"]).resolve(strict=True)
    result = {}
    for folder in [root]+sorted(root.iterdir()):
        if folder.is_symlink() or not folder.is_dir() or folder.resolve()!=folder:
            continue
        if all((folder/name).is_file() and not (folder/name).is_symlink()
               for name in ("intro.wav","outro.wav")):
            key = "default" if folder==root else sha256(folder.name.encode()).hexdigest()
            result[key] = folder
    return result


def jingles(bank="default"):
    folder = banks()[bank]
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
            if stopping:
                controls = '<button name="action" value="stop">Zurück zum Auto-DJ</button>'
            else:
                pairs = "".join(f'<option value="{key}">{escape("Standard" if key=="default" else path.name)}</option>'
                                for key,path in banks().items())
                disabled = " disabled" if not state or state["busy"] or not pairs else ""
                if not pairs:
                    pairs = '<option>intro.wav und outro.wav im Jingle-Ordner ablegen</option>'
                controls = (f'<label>Quelle<select name="source"><option value="dj">Mixxx oder VirtualDJ</option>{options}</select></label>'
                            f'<label>Jingle-Paar<select name="bank">{pairs}</select></label>'
                            f'<label>Maximale Live-Zeit<select name="minutes">{times}</select></label>'
                            f'<button name="action" value="start"{disabled}>DJ-Session starten</button>')
            return handler.page('<!doctype html><html lang="de-CH"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<link rel="stylesheet" href="/portal.css"><title>DJ-Session</title>'
                '<body class="portal-login accounts portal-admin"><main><a href="/#studio">← Live Studio</a>'
                '<h1>Spontane DJ-Session</h1><p>Nur für den lokalen Pilotbetrieb. Kein Kalendereintrag.</p>'
                f'<p role="status"><strong>{status}</strong> · <a href="/adhoc">Aktualisieren</a></p>'
                f'<form method="post">{fields}{controls}</form>'
                '<p>Bei Mixxx oder VirtualDJ zuerst hier starten. Verbinde danach dein DJ-Programm innerhalb von 60 Sekunden und spiele Ton ab.</p>'
                '<p>Der Sender wartet auf Ton. Dann folgen Ansage, Live-Ton und Rückkehransage. '
                'Das Schliessen dieser Seite beendet die Session nicht.</p><a href="/live">DJ-Verbindung einrichten</a></main></body></html>')
        form = handler.read_form()
        if form.get("session")!=marker:
            return handler.send_error(403)
        with lock:
            current = read()
            if current["id"]!=form["version"]:
                return handler.send_error(409)
            row = dict(id=secrets.token_hex(16),source="",at=time.time())
            if form["action"]=="start":
                state = info()
                if not state or state["busy"] or state["id"]!=current["id"]:
                    return handler.send_error(409)
                row.update(source=form["source"],minutes=int(form["minutes"]),bank=form.get("bank","default"))
                validate(row)
                action = "DJ-Session starten"
            elif form["action"]=="stop":
                action = "DJ-Session beenden"
            else:
                return handler.send_error(400)
            record = accounts.begin_operation(token,action)
            status = 503
            try:
                atomic(command(),json.dumps(row))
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
