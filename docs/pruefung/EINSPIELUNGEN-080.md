# Kennungen und feste Einspielzeiten im lokalen Pilotbetrieb

Eine Kennung ist eine kurze Ansage mit dem Namen des Senders. Du kannst sie zum Beispiel nach jedem zweiten Lied spielen. Für eine Nachricht kannst du eine feste Uhrzeit wählen. Danach geht das unterbrochene Lied an derselben Stelle weiter.

## Einen Plan testen

1. Verwende eine eigene Testbibliothek. Lege darin Musiktitel, `kennung.mp3` und `news.mp3` ab. Die MP3-Dateien müssen mindestens zwei Sekunden lang sein.
2. Speichere das Beispiel als `einspielungen.json` in diesem Ordner. Passe beide Zeiten an. Wähle für den Start einen Zeitpunkt nach Abschluss von Import und Synchronisation. Das Z steht für UTC.
3. Starte den Import mit dem neuen Stand im isolierten Standalone-System. Der Befehl ersetzt den neuesten Plan im lokalen Core. Der Sender übernimmt ihn frühestens zur Startzeit beim nächsten Wechsel.

```json
{
  "starts_at": "2035-01-01T00:00:00Z",
  "jingle": {"file": "kennung.mp3", "every": 2, "gain_db": -6},
  "spots": [
    {"file": "news.mp3", "at": "2035-01-01T00:10:00Z", "priority": 90}
  ]
}
```

```sh
docker compose -f compose.standalone.yaml run --rm --no-deps import python3 publish_plan.py /music --inserts /music/einspielungen.json
```

Für eine Kennung allein genügt das Feld `jingle`. Ohne Startzeit beginnt der Plan rund 30 Sekunden nach der Vorbereitung. Für feste Zeiten brauchst du `starts_at`. Gib Dateien relativ zum Musikordner mit / an. Der Import nimmt diese Aufnahmen und identische Kopien aus der Musikrotation. Mindestens ein Musiktitel muss übrig bleiben. Verwende pro Import entweder `--set` oder `--inserts`.

## Regeln und Protokoll

- [Kennungen #46](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/46) folgen nach 1 bis 10’000 vollständigen Titeln. Ein unterbrochenes Lied zählt einmal. Der Pegel für Einspielungen ist standardmässig um 6 dB reduziert. Möglich sind ganze Werte von −24 bis 0 dB. Höre dir den Übergang mit deinen Dateien an.
- [Feste Einspielungen #47](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/47) haben Vorrang vor Kennungen. Passt die Kennung nicht mehr vor den Termin, entfällt sie. Bis zu 500 Termine sind möglich. Die höhere Priorität von 0 bis 100 gewinnt. Bei Gleichstand zählt zuerst die frühere Zeit, dann die Reihenfolge in der Datei.
- Der Import meldet auf der Fehlerausgabe `spot_skipped` mit der Nummer ab 1 und `conflict` bei Überschneidung oder `outside` bei einem Start ausserhalb der ersten 49 Stunden. Direkt aufeinanderfolgende Termine sind erlaubt.
- Der Sender meldet vollständig verstrichene Termine beim Überspringen mit `spot_missed`, Planrevision, Eintragskennung und UTC-Zeit in Millisekunden. Eine Unterbrechung kann die tatsächliche Wiedergabe verzögern. Die Uhrzeit bezieht sich auf den Plan. Dies ist keine Garantie für eine sekundengenaue Live-Ausstrahlung.

## Prüfung

`python -m unittest discover -s tests -p test_inserts.py -v` prüft mit FFmpeg und lokalen Testtönen die Abstände, den Pegel, die Rückkehr zur Musik, Zeitkonflikte und einen Zeitsprung am Sender. Der simulierte Plan ersetzt keinen 48-Stunden-Dauertest. Die öffentliche Ausstrahlung bleibt gesperrt.
