# Betrieb und Abnahme des Streamingservers

Stand 23.12.2026 · Die lokale Simulation und die Abnahme am laufenden Sender sind getrennt.

Der [interne Audiotest](TESTSTREAM.md) prüft zunächst nur den Weg von Liquidsoap über Icecast zum Client. Die folgenden Abnahmetests setzen zusätzlich echte Sendepläne und freigegebene lokale Medien voraus.

## Lokaler Integrationstest für Core 0.1

Im Projektverzeichnis `python -B -m unittest discover -s tests -p test_local_playout.py -v` ausführen. FFmpeg muss verfügbar sein, sonst werden die Medientests als übersprungen ausgewiesen. Der Test erzeugt Sinustöne als MP3 in einem temporären Ordner und errechnet die SHA-256-Prüfsummen der Dateien. Er benötigt weder Netzwerk noch Zugriff auf die Musiksammlung.

`LocalPlayout` arbeitet mit einem einzelnen lokalen Prozess und einem eigenen Medienordner. Die Dateien heissen `<sha256>.mp3`. `submit` prüft Station, Version, Revision, UTC-Zeit, Einträge, vollständige Dekodierbarkeit, Ausschnitte und Überlappungen. Erst danach wird eine Revision vorgemerkt. Am Titelwechsel prüft der lokale Planer die Dateien erneut. Der vorige Plan bleibt bei einem Fehler aktiv. Die lokale Statusdatei wird atomar ersetzt.

`approve` legt die lokale Freigabeliste mit Titel-ID, Prüfsumme und Interpreten-ID fest. `block` ersetzt die Sperrliste. `take` liefert am nächsten Übergang einen Eintrag oder vor dem Übergang keinen neuen Titel. Nach Planende bleiben die letzten sechs Titel, Dateiversionen und Interpreten für die Ersatzwahl gesperrt. Abgelaufene Beiträge werden ersetzt. Bei fehlendem zulässigem Ersatz meldet der Planer einen Fehler. Die Simulation prüft die Rückkehr einer neuen Revision und einen Neustart mit gespeicherter Historie.

Der Zeitraffer deckt 48 Stunden Ersatzbetrieb ab. Er ist kein externer Audiomitschnitt. Core-Netzabruf, tatsächliche Übergabe an den Live-Sender, akustische Kontrolle und Wiederanlaufzeit unter realen Ausfallbedingungen bleiben separat abzunehmen.

## Ressourcen im lokalen Pilot

Stichprobe vom 23.12.2026 unter Windows. Zwölf Titel mit durchschnittlich 393 Sekunden benötigten bei serieller Analyse im Mittel 0,475 Sekunden Laufzeit und rund eine CPU-Sekunde je Titel einschliesslich FFmpeg. Die Prozessgruppe belegte in der Spitze 74,9 MiB. Der adaptive Sender verbrauchte in einem separaten Stundenfenster mit zwölf Wechseln im Mittel 2,49 % eines Kerns, maximal 73,1 % in den Messintervallen und bis zu 195,7 MiB. Die Werte umfassen weder Docker insgesamt noch das Betriebssystem. Die Messungen sind keine Zusicherung für einen VPS. Auf dem Zielsystem mit gleichzeitiger Analyse, Stream und Dashboard unter Last erneut prüfen.

Zuerst die [NAS-Vergleichsmessung und Ausfalltests](KONZEPT-SELF-HOSTING.md) durchführen. 4 vCPU und 4 GB RAM bleiben ein Vergleichsprofil für einen späteren VPS. Die Bibliotheksanalyse beanspruchte auf diesem Rechner während eines Durchlaufs im Mittel rund zwei Kerne. Für kleinere Systeme zunächst nur einzelne Titel analysieren und vor einer Sammelprüfung die verbleibende Reserve messen. Für die Speicherplanung sind die aktuelle Bibliothek (rund 23 GB), eine lokale Sendekopie (rund 8 GB), Betriebssystem, Container, Protokolle und freier Platz für temporäre Kopien zu berücksichtigen. 80 GB sind für diese Stichprobe eine Planungsgrösse, keine garantierte Mindestanforderung.

## Start und laufender Betrieb

1. Freien Speicher und lokale Uhr prüfen. Medienverzeichnis, letzten gültigen Plan und zuletzt bestätigte Sperrliste laden.
2. Bei Core die letzte freigegebene Revision abrufen. Neue Medien in einen temporären Bereich schreiben. Dateigrösse, Prüfsumme, Dekodierbarkeit und gültige Ausschnitte prüfen. Erst nach Erfolg übernehmen.
3. Plan lokal dauerhaft sichern und zum vorgesehenen Titelwechsel aktivieren. Vorherige Revision bis zur erfolgreichen Umschaltung behalten. Aktive und vorgemerkte Dateien vor Bereinigung schützen.
4. Als Startwert alle 15 Minuten einen aktualisierten Plan anfordern. Bei erreichbarem Core jeweils mindestens 48 Stunden abspielbares Programm anstreben. Unter 24 Stunden warnen, unter 6 Stunden dringenden Alarm auslösen.
5. Den öffentlichen Stream von ausserhalb des VPS auf erreichbares und dekodierbares Audio prüfen. Zusätzlich Stille, Restlaufzeit, freien Speicher, letzte Synchronisation, Ersatzbetrieb und ausstehende Ereignisse überwachen.

## Störungen

| Beobachtung | Reaktion | Rückkehr |
| --- | --- | --- |
| Core nicht erreichbar | Lokal bestätigten Plan fortsetzen, Ereignisse puffern | Ereignisse nachliefern und aktuelle Revision prüfen |
| Download defekt | Temporäre Datei verwerfen, Revision ablehnen, Fehler melden | Neu laden und vollständig prüfen |
| Plan erschöpft | Lokale freigegebene Musik mit Wiederholungsschutz starten | Frischen Plan zum nächsten geeigneten Titelwechsel übernehmen |
| Beitrag abgelaufen oder gesperrt | Beitrag überspringen, freigegebene Musik einsetzen | Grund und tatsächlichen Start melden |
| Keine freigegebene Musik verfügbar | Separat freigegebene Notfallschleife verwenden, sonst Alarm und Wiedergabe stoppen | Freigaben und Dateien prüfen |
| Reserve gefährdet | Neue Downloads pausieren, unreferenzierte temporäre Dateien und Logs prüfen | Erst nach erneuter Platzprüfung fortsetzen |
| VPS nicht erreichbar | Extern alarmieren, Host und Netzwerk prüfen | Wiederherstellen und externen Audiotest durchführen |

Bei Rückkehr von Core keine abgelaufenen Sendungen nachholen. Bereits gespielte Titel vor der Neuplanung an Core melden. Bei einem Fehler mit der letzten noch gültigen Revision oder der Ersatzrotation weitersenden.

## Sicherung und Wiederherstellung

Konfiguration, Stationsdaten, Freigaben, Sperren und Spielhistorie täglich extern sichern. Musikoriginale separat sichern. Wiederherstellung auf einem isolierten System testen. Konfiguration und Daten einspielen, Medien nachladen, Prüfsummen vergleichen, dann einen internen Teststream abhören. Erst nach erfolgreichem Test auf den öffentlichen Ausgang schalten.

## Testprotokoll für die Pilotfreigabe

| Test | Durchführung | Erwarteter Nachweis |
| --- | --- | --- |
| Normalbetrieb | 48 Stunden mit lokalen Medien planen | Zeitrechnung berücksichtigt Überblendungen, keine fehlenden Dateien |
| Offline | Core für 48 Stunden trennen und Plan auslaufen lassen | Externer Mitschnitt zeigt fortlaufendes Audio und Wechsel zur Ersatzrotation |
| Rückkehr | Core während eines Ersatztitels starten | Kein Titelabbruch, Ereignisse genau einmal im Verlauf |
| Defekt | Eine neue Datei absichtlich verkürzt bereitstellen | Keine Teilaktivierung, alte Revision bleibt aktiv |
| Neustart | Ausspielung bei getrenntem Core neu starten | Lokaler Wiederanlauf, gemessene Ausfallzeit dokumentiert |
| Sperre | Titel lokal sperren, danach Ersatzrotation erzwingen | Titel bleibt ausgeschlossen |
| Kapazität | Download mit zu wenig freiem Platz simulieren | Reserve bleibt erhalten, laufende Medien bleiben verfügbar |

Zu jedem Lauf Datum, Softwareversionen, Planrevision, gemessene Unterbrechungen, Ereignisprotokoll und Ergebnis erfassen. Ein verkürzter Simulationstest ergänzt den 48-Stunden-Lauf.
