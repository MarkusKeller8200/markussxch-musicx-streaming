"""Publish only explicitly defined station fields. No remote assets or user HTML."""
from html import escape
import json
import os
from pathlib import Path
import re

FIELDS = {
    "operator": "Betreiber", "contact": "Kontakt", "responsible": "Verantwortung",
    "purposes": "Zwecke", "recipients": "Empfänger und externe Dienste",
    "retention": "Aufbewahrung und Protokolle", "requests": "Datenschutzanfragen",
    "storage": "Lokale Speicherung", "statistics": "Hörerstatistik und Standortauswertung",
    "reports": "Fehlermeldungen", "scope": "Geltungsbereich", "review": "Prüfung durch und Stand",
    "music": "Musikrechte", "art": "Cover", "lyrics": "Liedtexte",
    "ai": "KI-Beiträge", "broadcast": "Senderechte",
}


def asset(name, limit):
    root = os.getenv("MXT_STATION_DIR")
    if root:
        try:
            path = Path(root) / name
            if path.is_file() and not path.is_symlink():
                with path.open("rb") as src:
                    data = src.read(limit+1)
                if len(data) <= limit:
                    return data
        except OSError:
            pass
    return b""


def logo():
    data = asset("logo.jpg", 512*1024)
    return data if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9") else None


def settings():
    try:
        raw = json.loads(asset("station.json", 65536))
    except (ValueError, RecursionError):
        return {}
    if not isinstance(raw, dict):
        return {}
    result = {}
    for key in (*FIELDS, "name", "accent", "secondary", "terms"):
        value = raw.get(key)
        if isinstance(value, str) and 0 < len(value.strip()) <= (48 if key == "name" else 2000):
            result[key] = value.strip().encode("utf8", "replace").decode()
    return result


def broadcast_name():
    # One printable line only. The pilot reserves these identifiers for routing.
    name = settings().get("name", "")
    if not name or not name.isprintable() or name in (
            "MusiCX Smart", "MusiCX Adaptive", "MusiCX Radio", "MusiCX Auto-DJ"):
        return "MusiCXtream"
    return name


def colors(data):
    style = ""
    for key, var in (("accent", "cyan"), ("secondary", "lilac")):
        color = data.get(key, "")
        if re.fullmatch("#[a-fA-F0-9]{6}", color):
            style += "--"+var+":"+color+";"
    return (":root{"+style+"}").encode()


def panel(data):
    missing = [label for key, label in FIELDS.items() if not data.get(key)]
    parts = ["<h2>"+escape(data.get("name", "MusiCXtream"))+" · Betreiber und Datenschutz</h2>"]
    if missing:
        parts.append("<p><strong>Vor öffentlicher Freigabe ergänzen und prüfen</strong> · "+
                     ", ".join(missing)+"</p>")
    parts.append("<p>Beim Abruf des Players und des Streams erhält der ausliefernde Server die IP-Adresse. "
                 "Das gilt auch bei Einbettung. Je nach Einrichtung führen Server und vorgeschaltete Dienste "
                 "Zugriffsprotokolle. Die lokale Statistik kann Verbindungen zählen und geografisch gruppieren. "
                 "Für diese Hinweise werden keine externen Inhalte geladen.</p>")
    parts.append("<dl>")
    for key, label in FIELDS.items():
        parts.append("<dt>"+label+"</dt><dd>"+escape(data.get(key, "Angabe offen"))+"</dd>")
    if data.get("terms"):
        parts.append("<dt>Nutzungsbedingungen</dt><dd>"+escape(data["terms"])+"</dd>")
    parts.append("</dl><p>MusiCXtream · Software unter GPL-3.0. Die Softwarelizenz erteilt keine Rechte "
                 "an Medien oder deren Ausstrahlung. Die Prüfung liegt beim Betreiber.</p>"
                 '<a href="https://github.com/MarkusKeller8200/markussxch-musicx-streaming" '
                 'target="_blank" rel="noopener noreferrer">Quellcode auf GitHub ↗</a>')
    return "".join(parts)


def page():
    return ('<!doctype html><html lang="de-CH"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Betreiber und Datenschutz</title><link rel="stylesheet" href="/station.css">'
            '<body><main><h1>Radio hören</h1>'
            '<p>Drücke auf Wiedergabe. Falls du nichts hörst, prüfe zuerst die Lautstärke '
            'im Player und am Gerät. Wähle das richtige Ausgabegerät. Öffne den Player bei '
            'einer Einbettung über den Pfeil in einem eigenen Fenster.</p>'
            '<p>Steht dort «Offline», warte kurz und starte die Wiedergabe erneut. '
            'Bleibt der Sender stumm, nutze den Kontakt unter den Betreiberangaben.</p>'
            +panel(settings())+'</main></body></html>').encode()


if __name__ == "__main__":
    data = settings()
    missing = [key for key in FIELDS if not data.get(key)]
    if missing:
        raise SystemExit("Offene Angaben vor öffentlichem Betrieb: " + ", ".join(missing))
    print("Felder ausgefüllt. Inhalt und Rechte muss der Betreiber prüfen.")
