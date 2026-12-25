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

## Playlist-Import

Im Set-Editor die Quelle wählen, «M3U importieren» anklicken und eine lokale M3U8-Datei in UTF-8 auswählen. Maximal 500 Einträge und 1 MiB. Die Datei enthält Verweise auf MP3-Titel. Der Browser öffnet keine darin genannten Pfade. Er sucht in der MusiCX-Bibliothek, behält die Reihenfolge und lässt Wiederholungen zu. Fehlende und mehrdeutige Treffer vor dem Speichern einzeln zuordnen. Das Original bleibt unverändert.

### TagStudioSX

Abgleich mit [setexport.m3u8](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/030870fae16a075583ff757445777bd93cae5f9e/setexport.py) und den [Exporttests](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/030870fae16a075583ff757445777bd93cae5f9e/tests/test_setexport.py) für [#35](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/35) und [#36](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/36). Ein optionales `#PLAYLIST` benennt das Set. `#EXTINF` liefert die Beschriftung. Die Dauer stammt aus dem zugeordneten Katalogeintrag. In den beiden externen Importmodi dürfen bei vorhandener Beschriftung relative Elternordner vor dem Dateinamen stehen. Der normale Import bleibt streng. URLs und Netzwerkfreigaben sind ausgeschlossen.

Der aktuelle TagStudioSX-Export liefert keine Mixpunkte. Ohne Marken gelten Einstieg bei 0, Ende am Dateiende und vier Sekunden Überblendung zum nächsten Titel. Der letzte Titel läuft bis zum Ausstieg. Kurze Titel mit zu wenig Platz werden markiert.

Für den Austausch mit Marken unterstützt MusiCX folgende optionale Erweiterung. Der Exporter in TagStudioSX wurde hier nicht geändert.

```m3u
#EXTM3U
#PLAYLIST:Abend
#EXTINF:24,Beispiel - Erster Titel
#MUSICX:IN=0.125,OUT=20.125,FADE=3.5
Erster Titel.mp3
#EXTINF:24,Beispiel - Zweiter Titel
Zweiter Titel.mp3
```

Jede Zeile mit Marken gilt einmal für den folgenden Eintrag. IN und OUT sind bestätigte Positionen ab Dateianfang, FADE die Überlappung mit dem Folgetitel von 1 bis 16 Sekunden. Alle drei Werte stehen im Textformat in Sekunden mit höchstens drei Nachkommastellen. Beim Export aus Core Millisekunden durch 1000 teilen. 125 ms entsprechen 0.125 s. Keine unbestätigten Cues als Ausstieg einsetzen. Das Beispiel dauert 40.5 Sekunden.

### DJ.Studio

Für [#69](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/69) den [Playlist-Export](https://help.dj.studio/en/articles/8106079-exporting-mixes) als M3U8 oder M3U wählen. Die separat angebotenen Übergangsmarker für DJ-Software sind im Playlist-Export nicht zugesichert. MusiCX erkennt explizite MUSICX-Marken und VLC-Start- und Stoppzeiten. Unbekannte Kommentarzeilen werden gezählt. Beatgrids, Tempoverläufe und proprietäre Effekte werden nicht rekonstruiert.

Nach dem Zuordnen die Blenden prüfen, «Im Wochenplan eintragen» wählen und die Sendung speichern. Über «Vorhören» am Eintrag spielt der Browser die gespeicherte Kopie. Erneutes Drücken oder Verlassen der Seite stoppt die Vorschau. Der Sendepuffer bleibt unverändert.

Mit `node --test tests/studio.test.cjs` die Beispieldaten prüfen. Drei Titel zu 24 Sekunden beginnen bei Standardblenden nach 0, 20 und 40 Sekunden und enden nach 64 Sekunden. Die Tests verwenden simulierte Audioquellen. Ein Originalexport aus DJ.Studio und ein Hörvergleich stehen aus.

### Eigene Suno-Titel

Stand 25.12.2026 zu [#70](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/70). [Suno MCP](https://suno.com/mcp) beschreibt Musikproduktion und Speicherung in der Bibliothek. Für einen automatischen Abruf bestehender Titel inklusive Audiodateien und Cover konnte ich keine unterstützte Schnittstelle mit dokumentierten Kontorechten bestätigen. Es wurde kein Konto verbunden. Der [offizielle Download](https://help.suno.com/en/articles/2409921) erlaubt die Auswahl eigener Titel. Für den lokalen Import die ausgewählten MP3-Dateien oder das heruntergeladene ZIP in der Bibliothek auswählen. Nur eigene, zur Nutzung freigegebene Titel verwenden. Der Import verarbeitet alle MP3s im gewählten ZIP. Das Archiv darf bis zu 64 MiB und 128 Einträge enthalten, davon maximal 32 MP3-Dateien mit zusammen höchstens 128 MiB entpackt und einzeln höchstens 64 MiB. Unterstützt werden unkomprimierte und mit Deflate gepackte Einträge. Geschützte Archive werden abgewiesen. Das Programm öffnet keine Pfade aus dem Archiv. Eingebettete ID3-Tags und Cover bleiben erhalten. Separate Bilder und weitere Dateien werden übersprungen. Bytegleiche MP3s werden nicht erneut gespeichert. Nach einem Abbruch die Ergebnisliste prüfen und bei Bedarf erneut importieren. Die Audioanalyse von ZIP-Titeln kann in der Bibliothek nachgeholt werden. Es gibt keinen automatischen Suno-Download oder Abgleich.

### Vergleich mit einem Beispielset

[Die Testliste](../tests/fixtures/dj-studio-example.m3u8) ist ein konstruiertes Beispiel mit expliziten VLC-Marken. MusiCX meldet die abweichende Dauer an Position zwei. Die drei Ausschnitte dauern je 20 Sekunden. Bei je vier Sekunden Überlappung umfasst die Vorschau 52 Sekunden. Der Linux-Browsertest prüft die Audiosignale der gespeicherten Reihenfolge und beider Blenden. Die Liste stammt aus keinem Kundenprojekt. Die optionalen Marken müssen in der Datei stehen, damit sie übernommen werden.
