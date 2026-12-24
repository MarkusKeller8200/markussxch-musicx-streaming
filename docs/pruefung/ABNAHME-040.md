# MusiCXtream 0.4.0 · Prüfstand und Entscheidungen

Entwicklung vom 24.12.2026. Die bisherige Senderversion bleibt aktiv. Tests immer mit eigenem Datenverzeichnis, freien Ports und dem [synthetischen Testsatz](NAS-PILOT.md) durchführen. Originale nur lesend einbinden. Keine Freigaben für öffentliche Musik oder Songtexte werden vorausgesetzt.

## Rechner, Core und Sender · #181 #182 #197

Der Einzelhost bleibt Standard. Auf dem Arbeitsrechner liest der Import eine MP3 nach der anderen. Der Core prüft die Dauer durch Dekodieren. Der Worker ermittelt BPM, Raster und Struktur. Er behält ID3-Cues und das explizite Raster bei. Nur die kompakten Ergebnisse und die geplanten Zeiten gehen an den Core. Die Ausspielung braucht weder den Analyse-Cache noch einen Zugriff auf das Musikverzeichnis.

1. Einzelhost nach [NAS-Pilot](NAS-PILOT.md) starten. Im Testprofil optional `MXT_KIB_S=512` setzen. Der Wert begrenzt den mittleren MP3-Nutzdatenstrom je Import. Base64, HTTP und kurze Blockspitzen kommen hinzu. Null bedeutet unbegrenzt.
2. `radio run --rm import` ausführen und im Sendemonitor den Stand kontrollieren. Der Fortschritt liegt mit Zeitstempel im lokalen Volume `jobs`. Die Anzeige gilt für die Installation, auf der der Import läuft. Ein zeitlich alter Zwischenstand kann ein abgebrochener Lauf sein.
3. Nur den Import während eines grossen Titels unterbrechen und erneut aufrufen. Der Core bestätigt die Byteposition. Die Übertragung setzt bei dieser Position fort. Ein identischer zweiter Lauf überträgt keine MP3-Blöcke. Der Worker verwendet Ergebnisse mit passendem Hash, BPM, Dauer, Version und Prüfsumme erneut. Eine unterbrochene Analyse startet für den betroffenen Titel neu.
4. Der Worker sendet Blöcke bis 512 KiB über `POST /v1/uploads/{sha256}`. Der Core prüft freien Platz für den Rest und 64 MiB Reserve pro Datei, Blockprüfsumme und Gesamtdatei. Unfertige Dateien bleiben als `.part`, verworfene als `.invalid` ausserhalb des Plans. Alte Teilstände belegen Platz. Ein Konflikt mit manuell erfassten Daten oder einer abweichenden Analyse gleicher Version liefert 409. Bei einem Fehler bleibt die Planfreigabe aus. Es gibt keine automatische Medienlöschung.
5. Für zwei Hosts auf dem Controller zuerst nur Core starten. Einen vorhandenen lokalen Reverse Proxy mit vertrauenswürdigem HTTPS-Zertifikat auf 127.0.0.1:18083 richten. Nur den privaten Testzugang erlauben, Autorisierungsheader weiterleiten und nie protokollieren. Keine öffentliche Portfreigabe. Die beiden anderen Hosts brauchen `MXT_CORE=https://…` in ihrer jeweiligen lokalen Umgebung. Bei getrennter Installation die HTTPS-Verbindung vor dem ersten Upload prüfen.

```sh
# Controller
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.controller.yaml up -d --build core
# Sender mit lokalem Notfallmaterial
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.sender.yaml up -d --build icecast liquidsoap sender web player
# Arbeitsrechner
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.worker.yaml run --build --rm --no-deps import
```

Auf jedem Host eigene lokale Werte erzeugen. Nur Sender-Schlüssel zwischen Controller und Sender abgleichen, Worker- und Planfreigabeschlüssel nur zwischen Controller und dem zum Publizieren berechtigten Arbeitsplatz. Die Compose-Basis verlangt auch für ungenutzte Dienste lokale Platzhalter. Der Worker benötigt den Admin-Schlüssel ausschliesslich für die abschliessende Planfreigabe. Die Senderdienste erhalten ihn nie. Keine Zugangsdaten einchecken.

Auf dem Sender mindestens 48 h Nettovorrat ablesen. PC ausschalten, dann Core stoppen und getrennt einen Verbindungsunterbruch simulieren. Den Stream während mehrerer Wechsel dekodieren. Bei Rückkehr alte Revision, defekte Datei, anschliessend vollständige neuere Revision anbieten. Pro Ereignis darf es im Verlauf nur einen Eintrag geben. Verkürzter Test für Pufferende und Rückkehr in `tests/test_station.py` und `tests/test_local_playout.py`. Den echten Zweihosttest separat protokollieren.

## Vergleich und Dimensionierung · #198 #196 #180

`python3 mix_benchmark.py neuer-ordner` erzeugt eigene Testdaten und rendert offline dieselben vier Einträge mit drei Übergängen. Es gibt keine Verbindung zu Icecast. Ein kurzer Übergang läuft im Hybridmodus live, die beiden längeren kommen aus dem Cache. Schlüssel enthalten Planzeiten, Medienkennungen und beide PCM-Prüfsummen. Ein fehlender oder beschädigter Treffer führt zu einer einzigen linearen Blende. Der Test bricht bei veränderter Länge oder unterschiedlichem PCM zwischen Live-, vorberechnetem und hybridem Verfahren ab. Für die echte Sendung bleibt der bisherige Live-Modus aktiv.

Lokaler Windows-Versuch mit 49 h geplantem Vorrat und 154 s dekodierter Vergleichsfolge. Einzelne Laufzeiten sind keine Kapazitätsgarantie. Der zweite Durchgang kann vom Betriebssystem-Cache profitieren.

| Verfahren | Zeit pro Blende in ms | Max. CPU-Zeit je Blende in ms | Ergebnis |
|---|---:|---:|---|
| Live | 65,94–128,82 | 125 | Referenz |
| Vorberechnung | 59,18–129,11 | 125 | 1 764 192 Byte Cache |
| Abruf | 5,65–9,10 | unter Messauflösung | identisch |
| Hybrid | 1,52–55,92 | 62,5 | identisch |
| Einfache Blende | 48,35–91,68 | 93,75 | gleiche Länge, andere Kurve |

Für alle Varianten betrug die Ausgabe 27 165 600 Byte. Gemessene Python-Spitze für das erste Paar rund 2,3 MB. FFmpeg und Systemlast separat messen. Prüfsummengleichheit erfasst keinen absoluten Beatfehler im Original. Die Hörprobe und der Vergleich auf beiden Synology-Geräten bleiben offen. Nach [NAS-Pilot](NAS-PILOT.md) die gleichen Laststufen, Backup-Last und den 72-h-Lauf mit 48 h ohne Core durchführen. `pilot_report.py` meldet zusätzlich CPU-Spitzen, stärkste Kernauslastung, I/O und Messlücken über 20 s. Ein VPS oder zweiter Sender kommt erst bei belegtem Engpass oder erforderlicher Standorttrennung in Frage.

## Windows, Bibliothek und Hörprobe

| Issues | Prüfschritt | Erwartung |
|---|---|---|
| #85 #90 | Start-MusiCX.cmd aus einem Pfad mit Leerzeichen zweimal starten. Terminal und CMD separat prüfen. Stop-MusiCX.cmd nur im Testsystem ausführen. | Fünf Aufgaben, Dashboard erst nach Bereitschaft, keine Doppelstarts. Fremde Prozesse und Messdaten bleiben erhalten. |
| #67 | `python live_check.py --status` | 48 h, eine Quelle, keine Lücke, mindestens 48 h Restvorrat und Nachfüllung. `source_changes` zählt direkte Quellenwechsel. `longest_ok_seconds` misst den längsten gültigen Abschnitt. |
| #110 #149 #151 | Umbenannte MP3 ohne Projekt prüfen, zweimal importieren, neu laden und vorhören. Analyse abbrechen und wiederholen. | Keine Dateinamen als Titel, Dubletten abgewiesen, Herkunft und Unsicherheit sichtbar. TagStudioSX schreibt in beattag.py nur das Raster. Eine bestätigte Takt-Eins bleibt bis zur Formatdefinition offen. |
| #16 #75 | Lauten und leisen Titel mit und ohne Mixdaten sowie mit frühem und normalem Ende abspielen. | Liquidsoap regelt nach der Mischung mit Ziel −15 und Verstärkungsgrenzen −10 bis +3. Geschützte Cues bleiben bestehen. Countdown und Rotation vergleichen. |
| #68 #102 #127 #164 | Im Studio identisches Paar über Haupt- und Testsender hören, schnelleres und langsameres Deck B vergleichen, Bewertung speichern. | Tonhöhe stabil, A unverändert, B kehrt sanft zurück. Bei Fehler klassische Blende. Keine automatische Korrektur unsicherer Messungen. 5-ms- und 1-ms-Messung mit derselben Obergrenze von 40 ms. |
| #33 | Im lokalen Studio Titel mit USLT, SYLT und ohne Text wechseln. | Text wird nur als Text angezeigt. Ohne Text verschwindet der Bereich. Zeitmarken folgen im Player der Titelposition abzüglich Browserpuffer. |

Für den lokalen Hörerplayer ist die Freigabe standardmässig leer. Nur für selbst freigegebene Testtexte `MXT_LYRICS_FILE` auf eine private JSON-Datei ausserhalb des Webverzeichnisses setzen. Das Objekt ordnet der 24-stelligen Katalog-ID den vollständigen SHA-256 der MP3 zu. Bei fehlender Datei, geändertem Inhalt oder ohne laufenden Katalogtitel liefert `/lyrics` ein leeres Objekt. Keine Suche nach fremden Titeln und keine Anzeige im kompakten Embed. Die Standalone-Installation ohne Windows-Katalog liefert keine Texte.

### Messwerte aus der Entwicklung

Im [ersten Docker-Durchlauf](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/51677414709) lag die WAV-Blende nach Reduktion der Frame-Dauer auf 10 ms dreimal bei 20 ms. Beide Messraster stimmten überein. Beim MP3-Vergleich lag der Betrag bei höchstens 20 ms im bisherigen und 16 ms im feineren Raster. Ein zusätzlicher Cue-Versatz von +20 ms brachte hier keinen Vorteil. Es wird keine pauschale Cue-Korrektur aktiviert. Der adaptive Windows-Sender ist ein anderer Signalweg.

Der Windows-Langzeittest wechselte nach 77 363 Sekunden die Quelle. Ein durchgehender Testlauf mit mindestens 48 Stunden auf derselben Quelle ist deshalb weiterhin erforderlich. Kein automatischer Neustart während des Piloten.

## Projektbetrieb · #170 #175

Die Core-Übernahme ist bereits geprüft. Bei #170 meldete der Blueprint beim Lesen der Labels HTTP 401. Die Projektleitung muss den vorgesehenen Actions-Zugang prüfen. Erst nach erfolgreichem Probelauf den bestehenden Abgleich verwenden. Keine manuellen Änderungen an Blueprint, Secrets oder Repository-Einstellungen.
