# Betrieb und Abnahme des Streamingservers

Entwurf 0.1 · 21.12.2026 · Testszenarien für den Piloten, noch nicht durchgeführt.

Der [interne Audiotest](TESTSTREAM.md) prüft zunächst nur den Weg von Liquidsoap über Icecast zum Client. Die folgenden Abnahmetests setzen zusätzlich echte Sendepläne und freigegebene lokale Medien voraus.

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
