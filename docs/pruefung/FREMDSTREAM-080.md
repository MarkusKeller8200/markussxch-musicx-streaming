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

`relay_sequence.py` prüft im Labor das erste Signal und begrenzt die Übernahme auf die vorgegebene Zahl von Audioframes. Fehlt das Signal vorab, entfällt der Wechsel. Nach der Ansage folgt auch bei Abbruch oder längerer Stille der Rückkehr-Jingle. Der Integrationstest startet eine eigene HTTPS-Quelle auf der Loopback-Adresse mit einem temporären Zertifikat und TLS 1.3. Der Sender bekommt keine Netzverbindung zur Quelle. Die Prüfroutine leitet den Ton über den lokalen DJ-Eingang weiter.

1. Der Zeitgeber startet die Ansage drei Sekunden vor dem vorgesehenen Wechsel. Bei fehlender Freigabe, belegtem Studio oder verspätetem Signal entfällt der Start.
2. Während der Ansage liefert die Teststation 530 Hz. Der Test verwirft die erste Probe und hält höchstens zwei Blöcke zu 100 ms vor. Eine volle Sekunde des alten Tons nach der Ansage führt zum Fehler.
3. Die Station liefert 1250 Hz und bricht drei Sekunden vor dem geplanten Ende ab. Die Prüfroutine muss den Rückkehrton mit 1540 Hz und danach den Auto-DJ an derselben Hörer-Verbindung erkennen.

Lokal lassen sich die Zeitsteuerung und Fehlerfälle mit `python -m unittest discover -s tests -p "test_relay*.py"` prüfen. Der Netzwerkversuch läuft in der isolierten Docker-Prüfung mit eigenen Tönen.

## Gespeicherten Termin im Labor prüfen

Der Docker-Test speichert einen einzelnen Montagstermin über die angemeldete Portal-Sitzung und liest ihn nach dem Neuladen aus dem Arbeitsbereich zurück. Der feste Montagstermin dient zur Prüfung des belegten DJ-Eingangs. Ein zweiter authentifizierter Verbindungsversuch muss während des ersten DJ-Eingangs mit HTTP 409 abgewiesen werden. Ein zweiter Durchlauf verwendet die echte Uhr. Der Test speichert nach dem Neustart des Portals einen Termin zur nächsten geeigneten vollen Minute und lädt die gespeicherte Version erneut.

### Übergabe und automatische Auswahl

- Nur der vertrauenswürdige Aufrufer von `relay_dispatch.release` übernimmt einen Plan. Er ersetzt die Stationsdatei atomar und lässt andere Daten des persönlichen Arbeitsbereichs weg. Im Test ist der Aufrufer die Docker-Prüfung. Das Portal selbst startet keine Sendung.
- `wait_for_plan` liest die Datei bis zur nächsten fälligen Ansage, berücksichtigt den Vortag und die nächste Woche und überspringt bereits verbuchte Termine. Bei einer Änderung vor dem Start oder einem Rückzug während der Wiedergabe bricht `dispatch` ab. Die Teststation ist lokal fest zugeordnet.
- Die Testumgebung erzeugt zwei WAV-Dateien aus eigenen Prüftönen. Die Dateinamen bestehen aus einer 24-stelligen hexadezimalen Medienkennung und der Endung `.wav`. Erlaubt sind hörbare Stereo-PCM-Dateien mit 16 Bit und 44,1 kHz bis 120 Sekunden. Dauer und Kennung müssen zum Plan passen.
- Der Test misst den Start des ersten Audioblocks vor der Kodierung. Der Hörerstream hat zusätzlich die übliche Pufferzeit. Ein separater Test vergleicht den wieder aufgenommenen Musikabschnitt bytegenau.

`relay_plan.planned` verarbeitet einen explizit ausgewählten Termin aus `musicx.week.v1`. Benötigt werden eine eindeutige Ereignis-ID, der lokale Starttag, die IANA-Zeitzone Europe/Zurich und ein Aufruf höchstens fünf Sekunden vor Beginn der Ansage. Die Audiodaten kommen aus einem vorgegebenen Bestand. Der Test öffnet keine URL aus einem Benutzerplan. Eine separate Zuordnung verbindet nur die Testadresse mit der eigenen HTTPS-Station. Der Ablauf prüft Freigabe, Ablaufdatum bis zum Ende der Rückkehr, die tatsächliche Dauer der Jingles und benachbarte Sendungen. Die Zeitumstellung verwendet die erste doppelte Stunde. Fehlende lokale Uhrzeiten werden abgewiesen.

Pro Station eine eigene dauerhafte SQLite-Datei vorsehen. In der Tabelle `relay_log` stehen der Hash der Termin-ID, der Starttag, der Status und der Änderungszeitpunkt. Weder Adressen noch Zugangsdaten werden gespeichert. Derselbe Termin am selben Tag wird höchstens einmal beansprucht. Auch nach einem Prozessabbruch verhindert der Eintrag `claimed` eine Wiederholung. Gründe sind unter anderem `studio_busy` (DJ aktiv), `missed` (zu spät), `conflict` (Überschneidung), `not_approved` (fehlende Freigabe) und `interrupted` (Quelle abgebrochen). Im Docker-Test liegen die Protokolle in temporären Testverzeichnissen.

Für den Sendebetrieb fehlen noch die Bedienung der Freigabe durch die Studioleitung, der dauerhafte Betrieb des Aufrufers, die Bereitstellung der Jingles aus der Musikbibliothek und ein isolierter Abruf zugelassener externer Quellen. Die öffentliche Ausstrahlung bleibt gesperrt. Siehe [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251).
