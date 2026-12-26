"""Explicit release of the signed-in administrator's plan for the local pilot."""
from datetime import datetime, date, timedelta
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import sqlite3
import threading
from zoneinfo import ZoneInfo

from relay_dispatch import release, rules_of
from relay_clips import prepare
from relay_plan import window
from relay_sources import approved


lock = threading.Lock()


def destination():
    root = os.environ.get("MXT_RELAY_OUT")
    return Path(root)/"schedule.json" if root else None


def version(path):
    try:
        with path.open("rb") as f:
            return sha256(f.read(1048577)).hexdigest()
    except FileNotFoundError:
        return "none"


def preview(snapshot):
    zone = ZoneInfo("Europe/Zurich")
    now = datetime.now(zone)
    entries = rules_of(snapshot)
    sources = approved()
    if len(entries)>500 or sum(row["mode"]=="relay" for row in entries)>64:
        raise ValueError("too many events")
    rows = []
    for item in entries:
        if item["mode"]!="relay":
            continue
        if not any(s["url"]==item["url"] and s["name"]==item["source"]
                   and s["until"]==item["until"] for s in sources):
            raise ValueError("source")
        days = ([date.fromisoformat(item["date"])] if item["date"] else
                [now.date()+timedelta(days=i) for i in range(8)])
        for day in days:
            bounds = window(item,day,zone)
            if bounds and bounds[0]>now.timestamp():
                break
        else:
            raise ValueError("past")
        if datetime.fromtimestamp(bounds[3]-.001,zone).date()>date.fromisoformat(item["until"]):
            raise ValueError("expired")
        for other in entries:
            for delta in range(-2,3):
                if other is item and delta==0:
                    continue
                span = window(other,day+timedelta(days=delta),zone)
                if span and span[0]<bounds[3] and bounds[0]<span[3]:
                    raise ValueError("collision")
        def fmt(t):
            return datetime.fromtimestamp(t,zone).strftime("%d.%m.%Y %H:%M:%S")
        repeat = "einmalig" if item["date"] else "wöchentlich "+" / ".join(
            ("Mo","Di","Mi","Do","Fr","Sa","So")[d] for d in item["days"])
        rows.append(f'<li><strong>{escape(item["source"])}</strong> · {repeat}<br>'
                    f'{escape(item["url"])}<br>'
                    f'Jingles · {escape(item["intro"].get("title",""))} / {escape(item["outro"].get("title",""))}<br>'
                    f'Ansage ab {fmt(bounds[0])} · Übernahme {fmt(bounds[1])} bis {fmt(bounds[2])}'
                    f'<br>Zurück bis {fmt(bounds[3])} · Quelle freigegeben bis {escape(item["until"])}</li>')
    if not rows:
        raise ValueError("empty")
    return "".join(rows)


def handle(handler,token,marker,method):
    path = destination()
    if path is None:
        return handler.send_error(404)
    accounts = handler.server.accounts
    invalid = (TypeError,ValueError,KeyError,OverflowError,RecursionError,AttributeError)
    try:
        if method=="GET":
            current = version(path)
            snapshot = accounts.workspace(token)
            fields = (f'<input type="hidden" name="session" value="{marker}">'
                      f'<input type="hidden" name="version" value="{current}">'
                      f'<input type="hidden" name="revision" value="{snapshot["revision"]}">')
            try:
                rows = preview(snapshot)
                plan = (f'<h2>Mein gespeicherter Entwurf</h2><ul>{rows}</ul>'
                        f'<p>Die Freigabe ersetzt den gesamten bisherigen Pilotplan. Beide Jingles werden als WAV-Kopien geprüft.</p>'
                        f'<form method="post">{fields}<button name="action" value="release">Für Pilot freigeben</button></form>')
            except invalid+(OSError,):
                plan = '<p>Keine Freigabe möglich. Prüfe Termine, Überschneidungen und Quellen im Wochenplan.</p>'
            state = ('<p>Kein Plan freigegeben.</p>' if current=="none" else
                     f'<p>Ein Pilotplan ist freigegeben.</p><form method="post">{fields}'
                     '<button name="action" value="withdraw">Freigabe zurückziehen</button></form>')
            return handler.page('<!doctype html><html lang="de"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>Fremdstreams im Pilotbetrieb</title><link rel="stylesheet" href="/portal.css">'
                '<body class="portal-login accounts portal-admin"><main><a href="/#week">← Wochenplan</a>'
                '<h1>Fremdstreams im Pilotbetrieb</h1><p>Zeiten für Zürich. Keine öffentliche Ausstrahlung.</p>'
                +state+plan+'</main></body></html>')
        form = handler.read_form()
        if form.get("session")!=marker:
            return handler.send_error(403)
        action = form["action"]
        if action not in ("release","withdraw"):
            return handler.send_error(400)
        operation = "Pilotplan freigeben" if action=="release" else "Pilotplan zurückziehen"
        with lock:
            if version(path)!=form["version"]:
                return handler.send_error(409)
            if action=="release":
                snapshot = accounts.workspace(token)
                if str(snapshot["revision"])!=form["revision"]:
                    return handler.send_error(409)
                preview(snapshot)
                rows = rules_of(snapshot)
                prepare(rows,path.parent/"clips")
                ready = {"values":{"musicx.week.v1":json.dumps(rows)}}
                preview(ready)
                if accounts.workspace(token)["revision"]!=snapshot["revision"]:
                    return handler.send_error(409)
            record = accounts.begin_operation(token,operation)
            status = 503
            try:
                if action=="withdraw":
                    path.unlink(missing_ok=True)
                else:
                    release(ready,path)
                status = 303
            finally:
                accounts.finish_operation(record,operation,status)
        handler.send_response(303)
        handler.send_header("Location","/relay")
        handler.send_header("Cache-Control","no-store")
        handler.end_headers()
    except PermissionError:
        return handler.send_error(403)
    except invalid+(FileNotFoundError,):
        return handler.send_error(400,explain="Plan, Quellen und Jingles pruefen.")
    except (OSError,sqlite3.Error):
        return handler.send_error(503)
