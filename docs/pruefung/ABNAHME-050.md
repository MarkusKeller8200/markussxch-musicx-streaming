# MusiCXtream 0.5.0 · Prüfstand vom 25.12.2026

## Dashboard und Studio

- [#215](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/215) · Die Versionsnummer unten in der Navigation öffnet `#releases`. Die Ansicht liest die installierte VERSION und die Kurztexte unter «In Kürze» aus dem mitgelieferten CHANGELOG. Unveröffentlichte Einträge bleiben verborgen. Bei unbekannter Version erscheint ein Hinweis. Auf schmalen Geräten steht der Link unter der horizontalen Navigation.
- [#192](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/192), [#193](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/193), [#212](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/212) · Die Wortmarke ist in [BRANDING](../BRANDING.md) definiert. Dashboard, Player und Projektseiten nutzen die lokale Schrift. Die [Versionsübersicht](https://markuskeller8200.github.io/markussxch-musicx-streaming/#versionen) wurde bei 375 px und am Desktop geprüft. Alle fünf Release-Texte und das Vorschaubild wurden veröffentlicht.
- [#109](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/109) · Im Live Studio unter «Mix Inspector» die Eins auf A oder B wählen. Erst «Bestätigen» speichert die Auswahl in diesem Browser. «Nach Raster» ist ein gültiger Wert (+0). «Automatisch» ist eine vorübergehende Hörwahl. «Zurücksetzen» entfernt die gespeicherte Bestätigung. Geänderte MP3-Bytes, Analysewerte oder inkompatible Beatpositionen verhindern eine Übernahme. Die Zuordnung verwendet SHA-256 und braucht deshalb localhost oder HTTPS mit Web Crypto. Bei geändertem Audio die Ansicht neu laden, damit die Vorschau die Datei neu einliest.
- Für einen getrennten Plan «Bestätigungen für Prüfplan exportieren» wählen und `python bar_plan.py --confirmed musicx-eins.json` mit dem Pfad zum Export ausführen. Die Prüfung liest die gepufferten Dateien. Sie kann bei grossen Bibliotheken dauern. Nur bei passendem Raster wird die Eins übernommen. Die Datei `confirmed-plan-preview.json` enthält die beiden Offsets. Der Sendeplan und die MP3-Dateien bleiben unverändert. Der Export enthält Dateiprüfsummen und Rasterdaten und bleibt lokal.
- [#110](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/110) · [TagStudioSX beattag.py](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/main/beattag.py) enthält BPM, ersten Beat und Konfidenz. Eine bestätigte Takt-Eins ist noch nicht definiert. Der Einzeldateitest mit umbenannter MP3 prüft diese Grenze. Der lokale Export ersetzt kein gemeinsames ID3-Format.
- [#29](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/29) · Getestet mit markierten Gesangsbereichen, Instrumentalpassage, Zeitdehnung, fehlenden und ungültigen Daten. Bei belegter Überlappung kommt nur eine belegbar freie Variante als Vorschlag in Frage. Reale Hörabnahme separat durchführen.

## Messverlauf und Hörvergleich

[#143](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/143), [#144](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/144), [#147](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/147) · Letzte vollständige lokale JSONL-Reihe mit zehn Messungen. Sechs Basswechsel und vier klassische Blenden, davon acht belastbare Startwerte mit 0 ms. Der Modusfilter sprang per Pfeiltaste auf die sechs Basswechsel. Die fünf Beatphasenwerte vor dem Equalizer sind vom gemessenen Startversatz zu unterscheiden. Bei einer fehlenden Angabe bleibt der Modus unbekannt.

[#122](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/122), [#124](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/124) · Auf denselben zehn Paaren die Sync-Vorschau mit `sync_audit.cjs --suggest` (FFmpeg-Pfad vor der Option) offline gerendert und die Bassphase in fünf Schritten separat geprüft. Keine Variante wurde automatisch empfohlen. Es wurden weder Titel noch Dateipfade ins Protokoll übernommen.

| Paar | Start | 25 % | Mitte | 75 % | Ende |
|---|---:|---:|---:|---:|---:|
| 1 | −31 | −31 | −41 | −41 | −41 |
| 2 | 7 | 7 | 7 | −3 | 7 |
| 3 | −7 | −7 | −7 | −7 | −7 |
| 4 | −11 | −11 | −11 | −11 | −11 |
| 5 | 7 | 7 | 7 | −3 | −13 |
| 6 | 36 | unklar | 136 | 136 | 136 |
| 7 | −7 | −7 | −7 | −7 | −7 |
| 8 und 9 | unsicheres Raster | – | – | – | – |
| 10 | 0 | 10 | 10 | 0 | 10 |

Alle Zahlen in ms. Der Wert bei Paar 6 betrifft die lokale Sync-Vorschau. Die Abweichung muss noch gehört und eingegrenzt werden. Aus diesem Vergleich lässt sich keine allgemeine Klangfreigabe ableiten.

[#160](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/160) · Für Messung 10 liegt der Beginn von Deck B bei 0 s, die Simulation +4 Takte bei 7,619 s. Der Basswechsel bleibt bei 3,780 s. Die Variante hat keine Messungs-ID. In der Hörprobe mit 50 % Monitorausgang Basis und Variante abwechseln. Der direkte Hörvergleich bleibt offen.

## Betrieb

[#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67) · `python live_check.py --status` meldet für den letzten Lauf ausschliesslich `source` unter `unmet`. Ein Wechsel in 2’878 Messungen, längster Abschnitt 26 h 30 min 44 s. Die Anzeige der verbleibenden Zeit bezieht sich auf den letzten Abschnitt. Ein abgeschlossener Fehlversuch bleibt fehlgeschlagen. Den nächsten Lauf mit unveränderter Quelle über 48 Stunden messen.

[#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) · Lokaler Offline-Vergleich mit synthetischem Plan, 154 s und jeweils 27’165’600 Byte. Live, Vorbereitung, Abruf und Hybrid lieferten identische PCM-Daten. Eine einfache Blende erzeugte eine andere Kurve bei gleicher Länge. Maxima der CPU-Zeit je Blende im Windows-Kurztest in dieser Reihenfolge 140,62 / 109,38 / unter Messauflösung / 62,50 / 62,50 ms. Python-Speicherspitze beim ersten Paar jeweils rund 2,30 MB. Die Werte schliessen externe Decoder aus. Keine Hochrechnung auf NAS oder VPS.

[#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196), [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197), [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180) · [NAS-Pilot](NAS-PILOT.md) mit identischem Plan auf beiden Geräten durchführen. `python pilot_report.py --profile nas72 dauer.jsonl` prüft 72 Stunden und mindestens zehn Hörer. Die 48 Stunden ohne Controller und Arbeitsplatz, tatsächliche Hosttrennung, Neustart, Backup und Audio am Ausgang separat belegen. Für einen späteren VPS-Vergleich `python pilot_report.py --profile vps48 dauer.jsonl` verwenden. Beide Profile melden fehlende Messwerte und Renderzeiten. Kein VPS bestellt.

[#170](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/170) · Der [Einstellungsjob](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/51315785305/job/158526204076) scheiterte bereits beim Lesen der Labels mit HTTP 401. Die Projektleitung muss den vorgesehenen Actions-Zugang prüfen. Danach Probelauf und kontrollierter Abgleich. Keine Zugangsdaten in Berichte aufnehmen.
