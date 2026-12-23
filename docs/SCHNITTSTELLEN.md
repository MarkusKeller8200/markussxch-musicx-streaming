# Datenaustausch v0.1

Für den Standalone-Piloten gilt [API v1](API.md) mit [OpenAPI-Vertrag](openapi.json). Die folgenden Entwürfe beschreiben zusätzlich geplante Funktionen.

Gemeinsamer Entwurf vom 21.12.2026 für TagStudioSX, Core und Streaming. Die Endpunkte sind Vorschläge. Alle Zeitstempel in UTC, Positionen und Dauern in ganzzahligen Millisekunden ab Audiobeginn. Für die redaktionelle Anzeige gilt Europe/Zurich.

## 1 · Import in Core

Das geplante TagStudioSX-Plugin übermittelt zuerst die Metadaten per `PUT /v1/tracks/{track_id}`. Core bestätigt die Übernahme oder fordert fehlende Medien an. Eine erneute identische Anfrage darf keinen zweiten Track erzeugen.

| Feld | Bedeutung |
| --- | --- |
| track_id | Vom Plugin dauerhaft gespeicherte, pfadunabhängige ID |
| sha256, bytes, duration_ms | Dateiversion als SHA-256 der gesamten MP3, Dateigrösse und gemessene Dauer |
| title, artists, year, genre | Titel, Künstlerliste, Jahr und Genre aus Tags |
| bpm, camelot | Positives Tempo und Camelot-Code 1–12 mit A oder B |
| grid | Optionales Objekt mit source, confidence und markers. Jeder Marker enthält pos_ms und bpm |
| cues | Liste mit pos_ms, optional end_ms, name, source und role |
| cover | Optionaler Hinweis auf eingebettetes Cover |

Quellen für Raster sind serato, analyse oder estimate. confidence liegt zwischen 0 und 1 oder ist unbekannt (null). Cue-Rollen sind unknown, mix_in, mix_out oder loop. Fehlende Marken als leere Liste senden. Nur bestätigte Mixpunkte zum automatischen Mischen verwenden. Sekunden beim Export einmalig in Millisekunden umrechnen. Positionen ausserhalb der Datei zurückweisen.

Eine Tagänderung erzeugt eine neue Dateiversion unter derselben track_id. Alte Versionen bleiben für aktive Pläne verfügbar, sofern die Freigabe fortbesteht. Cover für den Player aus der importierten Datei ableiten. Freigaben bleiben in Core.

## 2 · Übergabe an Streaming

Der Server holt mit `GET /v1/stations/{station_id}/plans/latest` den letzten freigegebenen Plan und mit `GET /v1/media/{sha256}` fehlende Dateien. Verbindungen authentisieren, Transport verschlüsseln und Berechtigungen auf die jeweilige Station begrenzen.

[Beispielplan](../examples/sendeplan.json) mit fiktiven Prüfsummen und nur zwei Einträgen zum Testen der Zeitrechnung.

- schema_version muss unterstützt sein. station_id muss zur lokalen Station passen. revision steigt pro Station. Gleiche Revision und gleicher Inhalt sind eine Wiederholung. Bei abweichendem Inhalt dieselbe Revision ablehnen.
- starts_at ist der Beginn des ersten Eintrags. Die Reihenfolge im Array ist verbindlich. entry_id identifiziert eine Ausspielung, sha256 die benötigte Datei.
- Die Spielzeit je Eintrag ist out_ms minus in_ms. Der nächste Titel startet um overlap_next_ms vor dem Ende des aktuellen Titels. Die Überlappung muss kürzer als beide beteiligten Ausschnitte sein. Der letzte Eintrag hat keine Überlappung.
- expires_at begrenzt zeitkritische Beiträge. Bei Ablauf vor dem Einsatz durch lokale Musik ersetzen. Gesperrte Dateien auch in bereits geladenen Plänen überspringen. Während eines Verbindungsunterbruchs ist nur die letzte lokal bestätigte Sperrliste verfügbar.
- Zuerst alle benötigten Dateien prüfen, dann den Plan als bereit melden. Am nächsten passenden Titelwechsel aktivieren. Bei Fehlern bleibt die letzte gültige Revision aktiv.

## 3 · Rückmeldung

`POST /v1/stations/{station_id}/events` nimmt Ereignisse mit event_id, occurred_at, revision, type und optional entry_id, track_id und reason entgegen. Typen sind ready, activated, rejected, started, finished, skipped, fallback und recovered. Bei lokaler Ersatzrotation kann entry_id fehlen.

Der Server speichert unbestätigte Ereignisse lokal und sendet sie nach Wiederverbindung erneut. Core verarbeitet jede event_id einmal. Nur tatsächliche Starts zählen für die Rotation. Verspätete Meldungen dürfen die Anzeige eines neueren Starts nicht überschreiben.

## Kompatibilitätstest

Beim Beispiel beginnt der zweite Titel um 12:03:56 UTC. Der Plan endet um 12:08:26 UTC. Für einen Integrationstest die Platzhalter durch Prüfsummen und Dauern echter Testmedien ersetzen. Zusätzlich falsche Prüfsumme, doppelte Meldung, unbekannte Version und veraltete Revision testen.
