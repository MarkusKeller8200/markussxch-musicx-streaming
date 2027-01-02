# MusiCXtream · Standalone-Pilot 0.3.1

[Schrittfolge, Testmusik, Auswertung und Entscheidprotokoll](../pruefung/NAS-PILOT.md)

Dieser Entwicklungsstand erweitert das [Betriebskonzept](../KONZEPT-SELF-HOSTING.md). Die erste Zielumgebung ist ein einzelner Linux-Host. Hardwarefreigabe und Kapazitätsgrenze sind offen.

## Zuständigkeiten

- Der Betreiber wählt lokale MP3-Dateien aus. Das Importwerkzeug liest sie schreibgeschützt, berücksichtigt Tempo und verfügbare Mixmarken und veröffentlicht einen Plan. Ohne brauchbare Analyse verwendet es eine einfache Blende. Es verlangt 49 Stunden nach Abzug aller Einstiegspunkte und Überlappungen. Zu kurze Pläne und Pläne über 10 000 Einträge oder 4 MiB werden vor Freigabe abgewiesen. Vor Ablauf erneut importieren. Diese Pilotvariante verlängert den Plan noch nicht selbst.
- Der Controller hält freigegebene Revisionen, Medienkopien, Titel und Empfangsjournal in core-data. Separate Worker können später Analyse und Vorbereitung auf einem lokalen Rechner übernehmen. TagStudioSX ist optional.
- Der Sender lädt fehlende Dateien über die [API](../API.md). Er prüft Inhalt und Laufzeit, speichert Plan und Position in sender-data und wechselt an einer Titelgrenze. FFmpeg dekodiert und kodiert, der Sender passt den Pegel der geplanten Überlappung an die Korrelation der Tonspuren an. Die adaptive Windows-Engine bleibt separat. Nach Planende läuft der freigegebene Ersatztitel. Bei Ausfall des Senders übernimmt der Liquidsoap-Mount über Icecast. Ein Ausfall des Hosts trifft alle lokalen Dienste.
- Der Player und die WebApp lesen Icecast und den Senderstatus. Die WebApp dient hier als Monitor. Beide haben den Sender-Datenträger nur lesend eingebunden. Der Player importiert station_read statt dashboard. Im Windows-Modus verwendet station_read weiterhin rolling mit Auto-DJ und Bibliothek. station_node benötigt weder GUI noch Zugriff auf die Core-Datenbank.
- Ein optionales Relay würde nur Audio und öffentliche Metadaten verteilen. Für einen Standortausfall braucht es eine unabhängige Quelle samt Reserve an einem anderen Ort. Gleicher Standort bedeutet gemeinsame Risiken bei Strom und Internet.

## Installation im getrennten Testnetz

Auf einem frischen Linux-System mit Docker Engine, Compose v2, Git und Python 3.11 oder neuer im Checkout arbeiten. Für Messungen zusätzlich FFmpeg auf dem Host bereitstellen. Ports 18081 und 18082 müssen frei sein. Den Windows-Piloten auf einem anderen Host belassen. Das Beispiel erzeugt neue lokale Schlüssel und überschreibt keine vorhandene Datei.

```sh
mkdir -p music emergency
python3 publish_plan.py --keys .env.standalone
python3 build_info.py --stamp
python3 build_info.py --check
```

Eigene freigegebene MP3s nach `music/` und eine kurze, eigenständige Reserve nach `emergency/backup.mp3` kopieren. Leserechte und Verzeichniszugriff für UID 10001 prüfen. Keine symbolischen Links verwenden. Die Optionen aus [.env.standalone.example](../../.env.standalone.example) bei Bedarf ergänzen. Schlüsseldatei privat sichern. Niemals die aufgelöste Konfiguration veröffentlichen.

```sh
radio() { docker compose --env-file .env.standalone -f compose.standalone.yaml "$@"; }
radio config -q
radio up -d --build --wait
radio run --rm --build import
radio ps
```

Der Build bezieht Debian-Images und Pakete, einschliesslich FFmpeg, Node.js, Liquidsoap und Icecast. Für eine Offline-Prüfung zuerst alle Images inklusive Import bauen, danach den Internetzugang im Testnetz sperren und `radio run --rm import` ausführen. Die Anwendung benötigt keine Cloud-Anmeldung oder private Dienste. Im Betrieb sprechen die Dienste intern über core:8080 und icecast:8000. Der Browser lädt lokale Assets. Projekt- und GitHub-Links führen bei Auswahl ins Internet. Die Host-Anmeldung und die lokalen Rollen-Schlüssel schützen den Pilotbetrieb. Ein Mehrbenutzer-Login ist hier nicht enthalten.

[Monitor](http://127.0.0.1:18081/#info) und [Player](http://127.0.0.1:18082/) über Loopback oder per SSH-Portweiterleitung auf dieselben lokalen Ports öffnen. Keine Portfreigaben am Router. Erst nach bestätigtem Titelwechsel und geprüftem Puffer den Ausfall testen.

```sh
radio stop web core
# Player weiterhören und mehrere Titelwechsel protokollieren
radio start core web
radio up -d --no-deps --build web
radio restart sender
```

Bei Updates vor dem Build den Stempel erneuern. Vor Rückbau beide Volumes konsistent sichern, Wiederherstellung in einem eigenen Testprojekt prüfen. `radio down` behält die benannten Volumes. Für den Rückweg bisherigen Windows-Checkout und dessen eigene Daten mit den [Startbefehlen](../../README.md) verwenden. Keine Testdaten in den laufenden Sender übernehmen.

## Betrieb im isolierten Testnetz

### Verbindungen und Abbruchgrenzen

Der isolierte Docker-Test prüft 1, 10, 50 und 100 Hörer, die Ablehnung des 101. Hörers und den Zugriff auf den Monitor. [#205](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/205) Nur die temporäre CI-Installation verwendet 104 Plätze. Je Stufe laufen die Verbindungen mindestens fünf Sekunden. Der Kurztest bricht bei über 80 % CPU im Messintervall, unter 20 % verfügbarem Arbeitsspeicher, Abbruch, fehlendem Monitor oder mehr als zwei Sekunden Datenlücke ab. Die Bytezahl ist die Summe der laufenden Lesevorgänge nach dem Verbindungsaufbau. Der Test ermittelt keine WAN-Kapazität. Stufen mit 250 oder 500 Hörern erst nach separater Prüfung der Reserven auf dem Zielsystem durchführen.

In `.env.standalone` kann `MXT_CLIENTS=12` gesetzt werden. Ohne Eintrag gilt ebenfalls 12. Zulässig sind ganze Zahlen von 5 bis 512 ohne Vorzeichen, Leerzeichen oder führende Nullen. Player und Icecast gemeinsam neu erstellen. Dafür ein Wartungsfenster vorsehen. Bei der Portalvariante die bisherige Compose-Kombination beibehalten.

Der Player zieht vier Plätze für beide Quellen, den Monitor und Statusabfragen ab. Bei zwölf Plätzen können acht Personen gleichzeitig über den Player hören. Die nächste Anfrage erhält HTTP 503 und eine Warteempfehlung von zehn Sekunden. Ein direkter Zugriff auf Icecast oder weitere Player-Instanzen umgehen diese Aufteilung. Deshalb Icecast im internen Netz belassen. Die Reserve ist keine Garantie gegen zusätzliche interne Verbindungen.

Im Testprojekt zuerst 1 und 8 Hörer prüfen. Für 10 Hörer das Limit auf 14 setzen. Für 50 und 100 Hörer das Limit auf 110 setzen. Erst nach stabiler Messung und ausreichender Bandbreite 250 und 500 mit Limit 512 prüfen. Als Startwerte für den Test gelten folgende Abbruchgrenzen. Bei einer Audiolücke über zwei Sekunden, fehlender Dekodierung, unerwartetem Verbindungsabbruch oder fehlendem Monitorzugriff sofort stoppen. Keine höhere Stufe bei weniger als 20 Prozent freiem RAM oder über 80 Prozent CPU- oder Netzlast für eine Minute. Je Stufe Dauer, Datenvolumen, Puffer, Spitzenlast und Abbrüche festhalten. Diese Werte sind keine Kapazitätszusage.

### Anschluss einer Betriebsplattform

| Gruppe | Dienste | Daten und Prüfung |
| --- | --- | --- |
| Infrastruktur | icecast, liquidsoap | Interne Verbindungen, Ersatzdatei unter `emergency/` nur lesbar |
| Anwendung | core, import, web | `core-data`, `jobs`, bei HTTPS auch `portal-data`. Import liest `music/` nur lesend. |
| Radio | sender, player | `sender-data` enthält Plan, Sendekopie und Position. Der Player hat nur Lesezugriff. |

Der lokale Monitor ist nur über Loopback oder einen geschützten Tunnel vorgesehen. Auf dem Host mit `curl --fail --max-time 5 http://127.0.0.1:18081/api/status` prüfen. Bei HTTPS das angemeldete Portal verwenden. Keine Zugangsdaten oder vollständigen Statusantworten ins Protokoll übernehmen. Nur Zeitpunkt, `live`, `fallback`, `services.revision`, `services.reserve_ms` und `services.free_percent` erfassen. Unter 48 Stunden Reserve eine Warnung auslösen. Die Höreroberfläche liefert keinen Verwaltungsstatus.

Der isolierte Linux-Test in `ci_standalone.py` startet mit leeren Volumes und Prüftönen. Mit einem Testlimit von 104 prüft er bis zu 100 Hörer, die Ablehnung der 101. Anfrage und die Monitorverbindung. Nach dem Ausfall und dem Neustart des Senders müssen dieselbe Planrevision und eine fortgeschrittene nächste Titelzeit erscheinen. Die Audioprüfung läuft unabhängig von der Titelliste. Externe Alarmierung, Wiederherstellung und Lastmessungen auf Zielhardware sind noch offen.

## Messprotokoll für NAS und VPS

Den gleichen Bestand und dieselben Testtitel auf DS918+ und DS1817+ verwenden. Beide haben gemäss Inventar vier Kerne und 16 GB RAM und stehen am selben Standort. Vorab DSM- und Container-Manager-Version, Compose-Unterstützung, Speichertest, freie Kapazität, USV, Upload und normale Hintergrundlast dokumentieren. Projektordner mit relativen Mounts übernehmen, Container Manager und Compose-Konfiguration abgleichen, Neustart und Rechte prüfen. Wo der Projektimport die Variablen nicht übernimmt, die obigen Compose-Befehle mit expliziter Umgebungsdatei verwenden.

| Test | Protokoll |
| --- | --- |
| Leerlauf und Radio mit Monitor | CPU je Kern und Dienst, verfügbarer RAM, I/O, Netz, Renderzeit, Restpuffer, freier Platz auf beiden Volumes |
| Import und paralleles Backup | Spitzen separat, Mixfristen, lokale Analyse gegen Analyse auf dem Host |
| 1, 10, 50, 100 Hörer | Limit und Abbruchgrenzen wie oben unter «Verbindungen und Abbruchgrenzen» prüfen. |
| 72 h auf besserem NAS | Durchgehend mindestens zehn gleichzeitige Hörer. Davon 48 h mit bestätigter Reserve ohne Controller und Arbeitsrechner. Audio extern auf Stille, Lücken und Metadaten prüfen. Danach neue Revision, Ereignisse und Wiederanlauf prüfen |
| VPS bei Bedarf | Dasselbe Profil mit 48 h Ziellast, Traffic, Kosten und Standortausfall vergleichen |

```sh
python3 pilot_measure.py --standalone --clients 1 --seconds 60 --output pilot-1.jsonl
python3 pilot_report.py pilot-1.jsonl
```

Je Stufe eine neue Datei verwenden. Der Test misst über Loopback die Zustellung, Pausen über zwei Sekunden, CPU unter Linux und freien Platz am Arbeitsort. Der erste Hörer dekodiert durchgehend und meldet Stille ab zwei Sekunden unter −50 dB. Bei den weiteren Hörern wird die erste Audioprobe geprüft. Der Test protokolliert Titelwechsel ohne Namen im Abstand von rund zehn Sekunden. Stille kann zum Programm gehören und muss geprüft werden. Zusätzlich Docker-Statistik, Volume-Belegung, DSM-Ressourcenmonitor und einen unabhängigen Mitschnitt über den gesamten Zeitraum auswerten. Gerätekennungen, private Pfade und Konten aus Berichten entfernen.

192 kbit/s ergeben bei durchgehender Nutzung in 30 Tagen rund 62,2 GB je Hörer oder 6,22 TB für 100 Hörer vor Protokollaufschlägen. 48 Stunden Musik bei 320 kbit/s benötigen rund 6,91 GB je Kopie. Für den Referenzbestand von rund 23 GB zusätzlich Platz für Originale, Core, Sender, neue Revisionen und Backups einplanen. Der Pilot räumt alte Medien noch nicht automatisch auf.

Abnahmevorschlag für die Ziellast sind fehlerfreies Audio ohne verpasste Fristen oder Speicherausfälle, mindestens 20 % freier Speicherplatz und maximal 75 % CPU-Auslastung im 95. Perzentil. Zuerst lokale Vorberechnung und Ressourcenlimits prüfen. Bei knappem Upload ein Relay vergleichen. Ein eigener Sender-VPS ist erst bei gemessenem Vorteil oder geforderter Standortunabhängigkeit begründet. Es liegen noch keine Messwerte der Zielgeräte vor.
