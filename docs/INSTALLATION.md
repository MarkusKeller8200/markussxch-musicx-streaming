# MusiCXtream installieren und aktualisieren

## Windows-Pilot

Installiere Python 3.11 oder neuer im PATH und Docker Desktop mit Linux-Containern und Compose v2. Entpacke die gewünschte Version in einen eigenen Ordner. Starte Docker. Öffne dort ein Terminal. Für den ersten Build brauchst du Internet.

Lies deine eigenen MP3-Dateien mit dem folgenden Befehl ein. Ersetze den Beispielpfad durch deinen Musikordner. Prüfe die Zahl der gefundenen Titel.
```
python music_library.py "D:\Musik"
Start-MusiCX.cmd
```
Öffne http://127.0.0.1:18081/ und prüfe Bibliothek und Puffer. Der Stream läuft auf Port 18000 unter /musicx.mp3. Öffne den Player auf http://127.0.0.1:18082/ und drücke auf Wiedergabe. Prüfe Ton und Titelwechsel. Der Starter kann auch Messungen starten. Beende den verwalteten Pilotbetrieb mit Stop-MusiCX.cmd erst nach Ende der Messungen.

## Lokale Ersteinrichtung

Nur für ein neues Projekt mit einem eigenen, zugriffsgeschützten Verzeichnis und leeren Volumes. Arbeite in der lokalen Konsole. Der Assistent öffnet keinen Netzwerkport. Für den Assistenten sind weder DNS noch ein externer Kontodienst nötig. Der erstmalige Image-Build braucht Internet oder einen vorbereiteten Offline-Transfer.

1. Unter Ubuntu den Projektordner öffnen. Auf DSM einen eigenen Projektordner und eine eigene Medienfreigabe vorbereiten. Die Befehle benötigen Python ab 3.11 und Docker Compose v2 in der lokalen Shell. Die DSM-Oberfläche allein führt den Python-Dialog nicht aus.
2. Eigene MP3-Dateien nach music/ und eine unabhängige Ersatzaufnahme nach emergency/backup.mp3 legen. Der Import liest die Musik als UID 10001. Alternativ einen absoluten Linux-Pfad oder einen Projektpfad mit ./ angeben. Keine symbolischen Links verwenden.
3. Statt des Befehls zur Schlüsselerzeugung einmal `python3 setup_station.py` ausführen. Sprache de oder en, Sender-ID und Musikordner bestätigen. Der Dialog prüft Lesbarkeit und Platz für mindestens eine Medienkopie. Zusätzlichen Platz für Datenbank, Puffer, Images und Sicherungen separat planen.
4. Bei Abbruch denselben Befehl wiederholen. Eingaben bleiben lokal in .env.setup-draft. Erst die ausdrückliche Bestätigung erzeugt .env.standalone. Existiert diese Datei schon, bricht der Assistent ab. Bestehende Installationen über den Updateweg pflegen.
5. Versionsstempel erstellen und die Funktion radio wie unten definieren. Bei lokalen Builds `radio --profile tools build` ausführen. Vor dem Start mit `radio run --rm --no-deps --pull never import python3 setup_station.py --check-import` die eingebundenen MP3-Dateien sowie Schreibrecht und Platz im Jobs-Volume prüfen. Erst dann Dienste starten und importieren. Der Import erstellt automatisch die Titelreihenfolge. Die Prüfung ersetzt keine Hörprobe.

### Optionales lokales Administratorkonto

Für das HTTPS-Portal müssen Zertifikate, getrennte Hostnamen und die persönliche TOTP-Zuordnung in accounts/admin-codes.json im geschützten Verzeichnis MXT_TLS_DIR bereits bereitliegen. Verwende Compose ab 2.24.4 und ein bereits gebautes Web-Image. Der folgende Schritt ist nur für ein leeres Portal-Volume vorgesehen.

```sh
radio -f compose.portal.yaml run --rm --no-deps --pull never web python3 setup_station.py --portal
```

E-Mail-Adresse, Passwort zweimal und einen aktuellen Einmalcode eingeben. Die Datenbank wird erst nach erfolgreicher Anmeldung übernommen. Bei Abbruch erneut starten. Für die nächste Anmeldung auf den nächsten Code warten. Das Konto hat die Rolle admin. Weitere Konten im Portal unter Konten mit der Rolle user anlegen. Den HTTPS-Betrieb mit derselben zusätzlichen Compose-Datei starten. Ein externer Proxy bleibt optional und darf keinen Studio- oder Verwaltungszugriff für Hörer öffnen.

Die Sprachwahl gilt für den Einrichtungsdialog. MXT_BITRATE gilt für Sender und Reserve (128, 192, 256 oder 320 kbit/s). MXT_AUTODJ wählt smart für Tempo und Mixpunkte oder path für sortierte Dateipfade mit Standardblenden. Ohne Angaben gelten 192 und smart. Die [DS918-Anleitung](../DS918.md) beschreibt den Betrieb ohne lokales Python. DSM, Proxy und die vollständige Offline-Installation auf einem zweiten Rechner sind noch zu prüfen.

## Docker auf dem Linux-VPS

Nutze für den Standalone-Test einen getrennten Rechner mit Docker Engine, Compose v2, Git und Python ab 3.11. Arbeite im entpackten Projekt. Die Ports 18081 und 18082 müssen frei sein. Erzeuge die Schlüssel nur beim ersten Einrichten. Bewahre die erzeugte Datei geschützt auf.
```
mkdir -p music emergency
python3 publish_plan.py --keys .env.standalone
python3 build_info.py --stamp
python3 build_info.py --check
```
Lege freigegebene MP3-Dateien in music/ und eine unabhängige Ersatzaufnahme in emergency/backup.mp3 ab. UID 10001 braucht Lesezugriff. Führe in derselben Shell Folgendes aus.
```
radio() { docker compose --env-file .env.standalone -f compose.standalone.yaml "$@"; }
radio config -q
radio up -d --build --wait
radio run --rm --build import
radio ps
```
Verbinde dich lokal oder über einen SSH-Tunnel. Port 18081 zeigt den lesenden Monitor, 18082 den Player. Core auf 8080 und Icecast auf 8000 bleiben im internen Docker-Netz. Prüfe Puffer, Ton und einen Titelwechsel. Die Windows-Steuerung steht im lesenden Monitor nicht zur Verfügung. Stoppe die Dienste kontrolliert mit radio stop. Verwende radio start zum erneuten Start der vorhandenen Container.

## Offline-Transfer des lokalen Builds

Die sieben Standalone-Images lassen sich für Linux auf x86-64 als geprüftes Paket übertragen. [#201](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/201) Verwende zwei vertrauenswürdige Testrechner mit Python ab 3.11 und Docker Compose v2. Nur für ein neues Projekt mit freien Ports. Ein Paket enthält die Images einschliesslich Programmcode, keine Laufzeitvolumes. Prüfe den Build-Kontext vorab auf private Dateien. Übertrage den passenden Projektstand separat und nutze eigene Schlüssel am Ziel.

Auf dem Baurechner im sauberen Projektstand nach Schlüsselgenerierung und Versionsstempel aus der Linux-Anleitung ausführen.

```sh
radio() { docker compose -p mxtoffline --env-file .env.standalone -f compose.standalone.yaml "$@"; }
radio --profile tools build
python3 offline_images.py ../paket --export-project mxtoffline
```

Übertrage den ausgegebenen SHA-256-Wert über einen getrennten vertrauenswürdigen Weg. Kopiere das Paket neben den gleichen Projektstand. Am Ziel die Funktion radio erneut definieren, Schlüssel lokal erzeugen, Medien und Ersatzaufnahme bereitstellen. Bei einer Abweichung oder einem Konflikt abbrechen.

```sh
read -r PRUEFSUMME
python3 offline_images.py ../paket --install-checksum "$PRUEFSUMME"
```

Nur wenn die Ausgabe mxtoffline lautet, ohne Registry-Zugriff starten.

```sh
radio up -d --no-build --pull never --wait
radio run --no-deps --pull never --rm import
radio ps
```

Der Test in GitHub prüft Export und Import auf demselben Docker-Host sowie den Importdienst ohne Pull. Der Nachweis auf einem leeren Host steht aus. Das Werkzeug vergleicht lokale Image-IDs. Die Tags mit latest sind lokale Compose-Namen. Sie belegen keine veröffentlichte Version.

### Vor einer separaten Veröffentlichung

- Freigegebenen Tag und Commit mit VERSION abgleichen. Debian trixie-slim, Python, FFmpeg, Node.js, CA-Zertifikate, Icecast und Liquidsoap pro Image mit exakten Paketversionen und Lizenzen erfassen. Weitergabe und Pflichtangaben anhand der Paketliste und docs/third-party.json prüfen. Basisimage per Digest und Paketquellen per Snapshot fixieren, bevor Reproduzierbarkeit zugesichert wird.
- Aus sauberem Checkout bauen, Unit- und Docker-Tests einschliesslich Wiederanlauf und Audio durchführen. Für jedes Image Versionsbezeichnung, Registry-Digest, Softwarestückliste und signierten Herkunftsnachweis zum Commit aufzeichnen.
- Vor dem Start die Signatur und Herkunft für genau diesen Digest gegen die freigegebene Workflow-Identität, das Repository, den Tag und den erwarteten Aussteller prüfen. Bei fehlendem Nachweis abbrechen. Anonymen Abruf nach Version und Digest separat auf leerem Rechner prüfen. Keine ARM64-Freigabe.

## Speicher und optionaler Analyserechner

Plane Platz für Originale, Docker-Images, temporäre Dateien, Puffer und Sicherungen ein. 48 Stunden MP3 mit 320 kbit/s brauchen rund 6,9 GB pro vollständiger Kopie. Das ist nur der Audioanteil. Prüfe den freien Platz auf jedem beteiligten Laufwerk.

Ein separater Rechner ist für den normalen Import nicht erforderlich. Für lokale Analysen mit dem Windows-Piloten brauchst du dort Python, Docker, Zugriff auf die MP3-Dateien und Platz für den lokalen Katalog und die Analyseergebnisse. Nutze die lokalen Pilotports. Öffne dafür keine zusätzlichen öffentlichen Ports. Prüfe vor der Übergabe Titel, Laufzeiten und Mixmarken.

## Portal getrennt sichern

Das Werkzeug benötigt Python ab 3.11. Stoppe die Bearbeitung und verwende eine vertrauenswürdige, private und verschlüsselte Ablage. Die Sicherung enthält Konten, Passwortprüfwerte und persönliche Studioentwürfe. Das Werkzeug selbst verschlüsselt sie nicht. Keine Sicherungen ins Repository legen.

Die folgenden Pfade sind Beispiele. Der Quellordner enthält `accounts.sqlite3` aus dem Portal. Bei Docker liegt sie in `portal-data` unter `.musicxtream/pilot/`. Verwende eine konsistente Kopie des gestoppten Portals. Der Zielordner darf noch nicht existieren. Sein übergeordneter Ordner muss vorhanden sein.

```sh
python3 portal_backup.py backup /privat/pilot /privat/sicherung-01 --station /privat/station
python3 portal_backup.py verify /privat/sicherung-01
python3 portal_backup.py restore /privat/sicherung-01 /privat/probe-01
```

Ohne `--station` sucht das Werkzeug die optionalen Dateien `station.json` und `logo.jpg` im Quellordner. Die SQLite-Kopie enthält die im Portal gespeicherten DJ-Sets und Wochenpläne. Daten im lokalen Browserspeicher, Originalmusik, Senderpuffer, Core, Schlüssel und zweite Faktoren musst du getrennt sichern. Die Prüfsummen erkennen Beschädigungen. Verwende ausschliesslich eigene vertrauenswürdige Sicherungen.

Vor einem Update die Ausgabe mit Version, Schemakennung und Zahl der Arbeitsbereiche festhalten. Für die Probe die ursprüngliche Softwareversion verwenden. Im getrennten Testportal die wiederhergestellte Datenbank und den Stationsordner zuordnen. Anmeldung, Set, Wochenplan und Sendername prüfen. Bei abweichender Version oder Prüfsumme bricht das Werkzeug ab. Die laufende Installation bleibt unverändert.

## Sicherung, Update und Rückkehr

Notiere Version und Projektordner. Prüfe die Versionshinweise der Zielversion. Sichere vor dem Wechsel nach dem kontrollierten Stopp alle Medien, Konfigurationen, Pläne und Datenbanken. Unter Windows gehören dazu die Projektdateien sowie die MusiCX-Ordner in %LOCALAPPDATA% und %TEMP%. Beim Standalone-Test zusätzlich .env.standalone, music/, emergency/ und beide Datenvolumes konsistent sichern. Prüfe die Wiederherstellung in einer getrennten Testumgebung.

Bewahre die alte Version auf. Verwende beim Update dasselbe Compose-Projekt und dieselben Volumes. Erzeuge keine neuen Schlüssel. Wiederhole den Build mit aktualisiertem Versionsstempel und prüfe Dienste, Bibliothek, Player und Puffer. Auf Windows starte nach dem Wechsel im neuen Programmordner wieder Start-MusiCX.cmd.

Bei Fehlern stoppe die neue Version. Stelle den alten Programmstand und die dazugehörige Sicherung gemeinsam wieder her. Starte die vorige Version und prüfe erneut Ton, Titelwechsel und Puffer. Lösche keine Volumes.

### Mobiler Player und Einbettung

Die Einbettung lässt sich in voller Breite, mit 375 und mit 320 Pixeln prüfen. Nach Netzverlust verbindet sich der Player wieder, wenn die Wiedergabe zuvor aktiv war. Unterstützte Geräte zeigen Titel und Interpret am Sperrbildschirm. [#63](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/63), [#64](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/64)

Im Pilotbetrieb auf dem Telefon «Live hören» antippen, Bildschirm sperren und pausieren. Danach erneut starten und zwischen WLAN und Mobilfunk wechseln, sofern der Pilot über beide Netze erreichbar ist. Bei Fehlern folgen maximal drei Versuche nach 10, 20 und 40 Sekunden. Ein manueller Stopp beendet alle Versuche. Gerätetest und öffentliche Freigabe stehen aus.
