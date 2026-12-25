# MusiCXtream installieren und aktualisieren

## Windows-Pilot

Installiere Python 3.11 oder neuer im PATH und Docker Desktop mit Linux-Containern und Compose v2. Entpacke die gewünschte Version in einen eigenen Ordner. Starte Docker. Öffne dort ein Terminal. Für den ersten Build brauchst du Internet.

Lies deine eigenen MP3-Dateien mit dem folgenden Befehl ein. Ersetze den Beispielpfad durch deinen Musikordner. Prüfe die Zahl der gefundenen Titel.
```
python music_library.py "D:\Musik"
Start-MusiCX.cmd
```
Öffne http://127.0.0.1:18081/ und prüfe Bibliothek und Puffer. Der Stream läuft auf Port 18000 unter /musicx.mp3. Öffne den Player auf http://127.0.0.1:18082/ und drücke auf Wiedergabe. Prüfe Ton und Titelwechsel. Der Starter kann auch Messungen starten. Beende den verwalteten Pilotbetrieb mit Stop-MusiCX.cmd erst nach Ende der Messungen.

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

## Speicher und optionaler Analyserechner

Plane Platz für Originale, Docker-Images, temporäre Dateien, Puffer und Sicherungen ein. 48 Stunden MP3 mit 320 kbit/s brauchen rund 6,9 GB pro vollständiger Kopie. Das ist nur der Audioanteil. Prüfe den freien Platz auf jedem beteiligten Laufwerk.

Ein separater Rechner ist für den normalen Import nicht erforderlich. Für lokale Analysen mit dem Windows-Piloten brauchst du dort Python, Docker, Zugriff auf die MP3-Dateien und Platz für den lokalen Katalog und die Analyseergebnisse. Nutze die lokalen Pilotports. Öffne dafür keine zusätzlichen öffentlichen Ports. Prüfe vor der Übergabe Titel, Laufzeiten und Mixmarken.

## Sicherung, Update und Rückkehr

Notiere Version und Projektordner. Prüfe die Versionshinweise der Zielversion. Sichere vor dem Wechsel nach dem kontrollierten Stopp alle Medien, Konfigurationen, Pläne und Datenbanken. Unter Windows gehören dazu die Projektdateien sowie die MusiCX-Ordner in %LOCALAPPDATA% und %TEMP%. Beim Standalone-Test zusätzlich .env.standalone, music/, emergency/ und beide Datenvolumes konsistent sichern. Prüfe die Wiederherstellung in einer getrennten Testumgebung.

Bewahre die alte Version auf. Verwende beim Update dasselbe Compose-Projekt und dieselben Volumes. Erzeuge keine neuen Schlüssel. Wiederhole den Build mit aktualisiertem Versionsstempel und prüfe Dienste, Bibliothek, Player und Puffer. Auf Windows starte nach dem Wechsel im neuen Programmordner wieder Start-MusiCX.cmd.

Bei Fehlern stoppe die neue Version. Stelle den alten Programmstand und die dazugehörige Sicherung gemeinsam wieder her. Starte die vorige Version und prüfe erneut Ton, Titelwechsel und Puffer. Lösche keine Volumes.
