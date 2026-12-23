# MusiCX – Gesamtkonzept

Entwurf 0.1 vom 21.12.2026 · Seit dem 23.12.2026 liegen Programmplanung und Ausspielung im selben Repository. TagStudioSX bleibt eigenständig. Verfahren, Schwellenwerte und Reihenfolge der Umsetzung sind Vorschläge.

[Core-Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/core/) · [Ausspielung](KONZEPT.md) · [Schnittstellen](SCHNITTSTELLEN.md) · [Beispielplan](../examples/sendeplan.json) · [Archiv](archiv/core/README.md)

## Ziel des Piloten

Ein Kanal soll 48 Stunden ohne Kontakt zur Planung ein abwechslungsreiches Programm abspielen und danach selbstständig mit lokaler Musik weitersenden. Der erste Pilot beschränkt sich auf Musik und einfache Übergänge. Redaktionelle Beiträge kommen hinzu, sobald die Ausspielung stabil läuft.

## Ausgangslage

Laut Bestandsangabe liegen rund 2’000 MP3 mit 320 kbit/s und insgesamt rund 21 GB vor. Interpret, Titel, Jahr, Genre, BPM, Camelot-Tonart und Cover sind gepflegt. Bei durchschnittlich 10,5 MB pro Datei sind dies rechnerisch höchstens rund 146 Stunden Audio. Cover und Tags belegen einen Teil des Platzes. Für die Planung zählt die gemessene Spielzeit pro Datei.

## Ausspielung · Beschluss vom 21.12.2026

MusiCX Streaming betreibt Liquidsoap und Icecast mit Docker Compose. AzuraCast dient nur als Vergleich. Core bestimmt die normale Reihenfolge. Der Streamingdienst prüft die Übergabe lokal und wählt Ersatztitel nur bei erschöpftem oder ungültigem Programm. TagStudioSX bleibt für die Originale zuständig. Der interne Teststream mit synthetischen Tönen prüft zunächst den Audioweg unabhängig von Core. Die [Schnittstelle](SCHNITTSTELLEN.md) bleibt unverändert.

## Systemgrenzen

```mermaid
flowchart TD
    T[TagStudioSX] -->|Metadaten und Medien| K[Katalog]
    K --> P[AI-DJ und Planung]
    R[Redaktion] --> P
    P -->|Freigegebener Plan| S[Streamingserver]
    K -->|Fehlende Medien| S
    S -->|Tatsächliche Wiedergabe| H[Spielhistorie]
    H --> P
    H --> W[Webplayer]
    S -->|Audiostream| W
```

TagStudioSX bleibt die Quelle der Musikdaten. Core ergänzt eigene Angaben wie Freigabe, Sperre, Rotation und Sendehistorie. Ein erneuter Import darf diese Angaben nicht überschreiben. Der Webplayer zeigt den zuletzt bestätigten Titel und kennzeichnet veraltete Daten bei einem Ausfall. Audio kommt direkt vom Streamingdienst.

## Von TagStudioSX zum Katalog

1. Für den ersten Versuch 30 Titel aus verschiedenen Genres mit und ohne Cue-Punkte auswählen. Dateidauer, Lesbarkeit, Cover und Pflichtfelder prüfen. Unklare Werte als Prüfaufgabe erfassen.
2. Gepflegte Camelot-Werte von 1A bis 12B übernehmen. Schreibweisen vereinheitlichen, Originalwert erhalten. Serato-Raster einschliesslich Tempowechseln erhalten. Eigene Raster aus Cache oder MP3-Tag übernehmen, sofern verfügbar.
3. Die geplante Erweiterung in TagStudioSX exportiert Änderungen gemäss [Schnittstelle](SCHNITTSTELLEN.md). Cache-Daten müssen explizit mitgeliefert werden. Bei einem reinen MP3-Transfer fehlen sie sonst.
4. Importe wiederholen und prüfen, ob Anzahl und Identitäten stabil bleiben. Erst danach den gesamten Bestand übernehmen. Fehlende Titel zunächst zur Prüfung markieren. Keine automatische Löschung der Originale.

### Vorhandene Funktionen und Lücken

[Stapelanalyse](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/main/web/gridscan.js) speichert zunächst im Cache. [beattag.py](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/main/beattag.py) beschreibt das optionale Feld `TXXX:TAGSTUDIO_BEATGRID` mit Tempo, erstem Schlag und Sicherheit. [cues.py](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/main/cues.py) liest Serato- und Mixed-In-Key-Marken. Ein Cue kann auch eine beliebige Sprungmarke sein.

Automatische Mixpunkte, zuverlässige Taktanfänge und Gesangserkennung bleiben Entwicklungsaufgaben. Den [MusicAnalyzer-Entwurf](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/main/docs/KONZEPT-MUSIKANALYSIEREN.md) vor einer eigenen Implementierung abgleichen. Die Original-MP3 bleiben beim Import unverändert.

## Rotation und Übergänge

- Zuerst nicht freigegebene, gesperrte, defekte und lokal fehlende Dateien ausschliessen. Redaktionell fixierte Beiträge und deren Zeitfenster berücksichtigen.
- Als Startwerte 48 Stunden Abstand pro Titel und 90 Minuten pro Interpret testen. Bereits gespielte und vorgemerkte Titel gemeinsam berücksichtigen. Bei mehreren Interpreten die beteiligten Künstler einzeln abgleichen.
- Unter den verbleibenden Titeln zuerst Sendungsgenre und bisherige Spielhäufigkeit berücksichtigen. Bei vergleichbarer Eignung nahe BPM und harmonische Nachbarn bevorzugen. Auf 8A passen etwa 8A, 7A, 9A und 8B. Die Zahl läuft von 12 wieder auf 1.
- Bei Engpässen zuerst Tempo und Tonart freigeben, dann das Genre erweitern, anschliessend Abstände schrittweise verkürzen. Jede Ausnahme mit Grund protokollieren. Freigabe und Sperren gelten immer.
- Standard ist eine kurze Überblendung. Für synchrones Mischen müssen beide Tracks geprüfte Raster und geeignete Übergangsbereiche haben. Einen ersten Schlag niemals automatisch als Taktanfang behandeln. Geprüfte Übergänge im Hörtest gegen die Standardblende vergleichen.

## Umsetzung und Abnahme

| Etappe | Nachweis |
| --- | --- |
| 1 · Katalog | 30 Testtitel zweimal importiert, keine Dubletten, Änderungen an Tags nachvollziehbar |
| 2 · Rotation | Sieben Tage simuliert, Abstände und Ausnahmen je Genre ausgewertet, keine gesperrten Titel |
| 3 · Streaming | 48 Stunden lokal abspielbar, Ausfall und Rückkehr gemäss [Betriebsplan](BETRIEB.md) getestet |
| 4 · Oberfläche | Administration kann sperren und freigeben, Webplayer zeigt auch im Ersatzbetrieb den tatsächlich gespielten Titel bei verfügbarer Rückmeldung |
| 5 · Redaktion | Freigegebene Jingles und KI-Moderationen zeitlich eingeplant, veraltete Nachrichten übersprungen, Musik als Ersatz verfügbar |

Vor dem öffentlichen Start sind Nutzungsrechte für Musik und Cover, Zielpublikum, Senderprofil, Streamingqualitäten und die Freigabe redaktioneller Inhalte zu klären. Die Wahl von Backend, Datenbank und Sprachanbieter bleibt offen.
