# Fremdstream planen · 0.8.0

Der Plan ist ein Entwurf. Er schaltet den Sender nicht um. Die öffentliche Ausstrahlung bleibt gesperrt. Die Tests verwenden nur eigene Prüftöne.

## Quelle hinterlegen

Nur die Betriebsverantwortlichen pflegen die Liste. Vorher die Erlaubnis zur Übernahme und ihren Geltungsbereich dokumentieren. Ein Eintrag allein weist keine Rechte nach. Keine Passwörter oder geheimen Links eintragen.

1. In einem eigenen Verzeichnis die Datei `approved.json` anlegen. Das Beispiel ist eine fiktive Adresse.
2. `MXT_RELAY_DIR` auf den absoluten Verzeichnispfad setzen. Beim bestehenden Compose-Aufruf vor dem Befehl als letzte Datei `-f compose.relay-plan.yaml` angeben. Der Webdienst liest das Verzeichnis nur. Ohne Docker kann `MXT_RELAY_FILE` direkt auf die Datei zeigen.
3. Ohne Liste kann kein neuer Fremdstream gespeichert werden. Nur HTTPS-Adressen ohne Zugangsdaten und Parameter verwenden.

```json
[{"name":"Teststudio","url":"https://news.radio.example/live.mp3","until":"2030-12-31"}]
```

## Im Programm eintragen

- Im Tagesplan «+ Fremdstream» wählen. Das gemeinsame Formular im Wochenplan öffnet sich für einen einzelnen Tag. Im Wochenplan startet es mit wöchentlicher Wiederholung.
- Datum oder Wochentage, Start, Ende und eine freigegebene URL wählen. Zwei verschiedene hörbare Jingles aus der Bibliothek auswählen. Der Browser prüft die Audiodateien beim Speichern.
- Beispiel für die Ansage vor 12.00 Uhr «Für die aktuellen Nachrichten schalten wir jetzt zum Teststudio.» Um 12.05 Uhr endet die Übernahme. Danach folgt «Wir schalten zurück zu unserem eigenen Programm.» Die Jingles brauchen zusätzlichen Platz vor und nach dem Zeitfenster.
- In der Vorschau die Zeiten für Zürich und Überschneidungen prüfen. Das Ende darf nach Mitternacht liegen. Die Freigabe muss bis zum Ende des Rückkehr-Jingles gelten. Bei der Zeitumstellung fehlende Zeiten vermeiden. Bei doppelter Uhrzeit gilt die erste.
- Den Entwurf im Wochenplan wieder öffnen. Die Planung bleibt im bestehenden Arbeitsbereich. Sie ist kein Sendeauftrag.

## Prüfung und offene Arbeiten

`relay_sequence.py` prüft im Labor das erste Signal und begrenzt die Übernahme auf die vorgegebene Zahl von Audioframes. Fehlt das Signal vorab, entfällt der Wechsel. Nach der Ansage folgt auch bei Abbruch oder längerer Stille der Rückkehr-Jingle. Der Integrationstest prüft die Tonfolge über eine durchgehende HTTPS-Verbindung mit simuliertem Ausfall.

Für den Sendebetrieb fehlen noch der isolierte Abruf mit Zeitlimits und Prüfung von DNS-Zielen und Weiterleitungen, die serverseitige Freigabeprüfung bei jedem Start, die automatische Ausführung mit Vorrangregeln für Live-DJs und die Protokollierung. Vor einem realen Einsatz die gesamte Kette mit einer eigenen Testquelle prüfen. Siehe [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251).
