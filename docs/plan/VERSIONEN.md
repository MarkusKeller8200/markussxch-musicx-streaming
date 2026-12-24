# MusiCX Streaming · Versionsplanung

Stand 24.12.2026. Die [GitHub-Meilensteine](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestones) zeigen den aktuellen Umfang und Fortschritt. Die bisherigen Phasen bleiben als fachliche Orientierung in den Issue-Titeln erhalten. Die Version bestimmt die Reihenfolge der Abnahme. Bereits implementierte Funktionen späterer Versionen können auf dem Pilotbranch vorhanden sein.

| Zielversion | Schwerpunkt |
| --- | --- |
| [0.1.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/4) | Sendeplan und Ersatzrotation |
| [0.2.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/5) | Adaptive Engine und Beatmatching |
| [0.3.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/11) | Dashboard, Player und Live-Studio |
| [0.3.1](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/14) | API v1, eigenständige Ausspielung und Sendemonitor |
| [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) | Musikbibliothek, lokale Audioanalyse, TagStudioSX und [NAS-Pilot mit VPS-Bedarfsprüfung](../KONZEPT-SELF-HOSTING.md) |
| [0.5.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/7) | Mixqualität und Hörvergleich |
| [0.6.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/8) | DJ-Sets, Importe und Programmplanung |
| [0.7.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/9) | Monitoring, Administration und Ausfallschutz |
| [0.8.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/10) | Live-Einspeisung und Sendebetrieb |
| [0.9.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/12) | KI-Moderation und Musikredaktion |
| [0.10.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13) | Serverbetrieb, Sicherheit und Webradio |

## Vom Vorschlag zur Abnahme

1. **Planen** · Neue Issues erhalten eine Kategorie, eine prüfbare Testliste und `triage`. Bei der Planung aus der Sammlung in die passende Zielversion verschieben. Die Zuordnung allein erteilt keine Freigabe.
2. **Freigeben** · Die Projektleitung bestimmt den Umfang und gibt einzelne Issues mit `_1 bereit` oder ausdrücklich im Chat frei. Bei Arbeitsbeginn folgt `_2 in Arbeit`. Vollständige Umsetzung im Pull Request mit `Refs #n` kennzeichnen, Teilumsetzungen mit `Teil von #n`.
3. **Testen** · Nach Merge und Bereitstellung steht das Issue auf `_3 Beta-Test`. Die Testliste an der bereitgestellten Version prüfen und Ergebnisse festhalten. Bei Fehlern das Issue zur Nacharbeit öffnen lassen bzw. auf `_2 in Arbeit` zurücksetzen.
4. **Fertig** · Die Projektleitung schliesst das Issue nach erfolgreicher Prüfung. Testliste vollständig abhaken, Dokumentation aktualisieren und Versions-Meilenstein beibehalten. Nach dem Schliessen darf kein Status-Label verbleiben.

Pro offenem Issue gilt genau ein Status-Label. Vor jeder Veröffentlichung die [Blueprint-Regeln](../GITHUB-ABLAUF.md) prüfen. Offene Arbeiten bei Bedarf neu planen. Eine Version erst nach ausdrücklicher Release-Freigabe veröffentlichen.

## 0.3.0 · Abnahme vom 23.12.2026

### In Kürze

Im Dashboard siehst du die Restzeit und den nächsten Übergang. Der Hörerplayer zeigt diese Zeiten auch auf eingebetteten Seiten an. Im Live-Studio kannst du zwei Titel vergleichen und verschiedene Übergänge vorhören.

### Geprüfter Umfang

- Zeitangaben und Pegelanzeige in Dashboard, Player und Live-Studio (#30, #31, #34).
- Zwei Wellenformen, lokale Filter- und Echo-Vorschau sowie Basswechsel nach Beatqualität im Pilotmodus (#40, #78, #125).
- Auswahl und Anzeige der aktiven Hörquelle, adaptive Weiterleitung und Rückfall auf Liquidsoap (#133, #134, #136, #138).
- Auswertung des Testsenders und Wiederanlauf der Messung (#132, #137, #142).

Die Version ordnet bereits vorhandene Pilotfunktionen nach technischer Prüfung zu. Der laufende 48-Stunden-Test und die subjektive Klangabnahme sind davon ausgenommen.

### Noch offen

Für [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) bleiben der Lautstärkeausgleich (#16), der Dauertest (#67), die Hörvergleiche und Mixkorrekturen (#68, #75, #102, #127), der Windows-Start und -Stopp (#85, #90), die schwankende WAV-Messung (#164) und die Actions-Anmeldung (#170) offen. Auch der Abhängigkeits-PR #2 ist dort eingeplant.

### Prüfnachweise

- #31 · Beide Python-Zeittests bestanden. Im JavaScript-Test mit simuliertem Audio für Player und iFrame nach Abbruch und erneutem Start wurden mit 3 s Puffer 01:00 / 04:00, Rest 02:40 und Mix in 02:36 angezeigt. Die Regeln für Zeilenumbruch und volle Breite bei schmaler Ansicht wurden am CSS geprüft. Der lokale Browserstart lieferte keine verwertbare Darstellung. Eine visuelle Kontrolle auf einem echten Mobilgerät steht aus.
- #78 · 92 Studio-Tests bestanden. Die Pegelprüfung mit Sinustönen bestätigt die getrennte Bassübergabe bei 50 Hz und weniger als 1 % Änderung bei 1,5 kHz. Die Tests prüfen Blende, Bass, beide Filter und Echo-Out. Ein separater Test von stopMix mit simuliertem Audiokontext bestätigt Abbruch, Schliessen und Rücksetzen der Anzeige. Kein Eingriff in den Sender.

Echo-Scratch ist lokal mit einem kurzen rückwärts abgespielten Audiopuffer und einer Hüllkurve machbar. Die zwei vorhandenen Echo-Verzögerungen allein können die Abspielrichtung nicht ändern. Geprüft wurde die Machbarkeit. Eine subjektive Klangbewertung erfolgte nicht.
- Die Einzelprotokolle zu #30, #34, #40, #125, #132–134, #136–138 und #142 stehen in den geschlossenen Issues. Die lokale HTTP-Prüfung war durch Socket-Rechte eingeschränkt. Die Release-Prüfungen laufen auf GitHub.

## Erste Abnahme

23.12.2026 · Die Projektleitung hat #67, #85 und #90 vor der Freigabe von 0.1.0 nach 0.2.0 verschoben. Für #167 prüft `test_launcher` die festen Neustartdateien und abgelehnte Doppelanforderungen.

23.12.2026 · 0.2.0 dokumentiert den geprüften Umfang der adaptiven Übergänge aus dem Pilotstand und beschleunigt die CI für reine Anzeigeänderungen. Die 17 noch offenen Aufgaben wurden in [0.3.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/11) weitergeplant. Dazu gehören der laufende 48-Stunden-Test (#67), die Windows-Abnahme (#85, #90), der Hörvergleich und die schwankende Messung der synthetischen WAV-Blende (#164). Die Freigabe bestätigt keine abgeschlossene Langzeitprüfung. Den Sender während der Messung weiterlaufen lassen.

## Technischer Prüfnachweis vom 23.12.2026

Geprüft auf dem [Pilotstand cd73616](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/commit/cd7361684ebba1c969f6268e31d57e3cdab6afe7). Lokal bestanden 181 Python-Tests mit `python -B -m unittest discover -s tests -v` und 92 Studio-Tests mit `node --test tests/studio.test.cjs`. Die Testnummern beziehen sich auf diesen Stand. Ergänzend gelten die in der [Übergabe](../UEBERGABE.md) und den Issues festgehaltenen Messungen und Hörproben. Die Projektleitung hat die Schliessung nachweislich erledigter Issues beauftragt. Der laufende 48-Stunden-Test und eine Release-Freigabe sind davon unabhängig.

| Issue | Geprüfter Umfang |
| --- | --- |
| [#7](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/7) | Der in docs/TESTSTREAM.md verlinkte Ubuntu-Lauf hat ohne Core über den lokalen Compose-Testport 7,99 Sekunden MP3 mit 440 und 660 Hz dekodiert. test_pilot prüft die Konfiguration. |
| [#9](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/9) | test_local_playout · Vertrag, Prüfsummen und atomare Ablehnung einer beschädigten Revision. |
| [#10](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/10) | test_local_playout · 48 Stunden offline mit Sperren, Neustart und Rückkehr simuliert. Der echte Dauertest bleibt separat in #67. |
| [#11](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/11) | Dashboard am Hauptstream geprüft. Beim Abruf von 96’000 MP3-Bytes wechselte die Hörerzahl von 0 auf 1 und zurück auf 0. Beide Kanäle zeigten in je 39 Fenstern wechselnde Pegel, die Startzeit der Quelle blieb gleich. test_dashboard prüft fehlende Metadaten und getrennte Quellen. Browserprüfung mit 375 px siehe #92, Stereoanzeige siehe Studio-Test 81. |
| [#12](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/12) | test_music_library · ID3, Camelot, Unterordner, erneuter Scan, defekte Datei und Bereichsabruf geprüft. Suche, Filter und unabhängiges Vorhören sind im Projektstand dokumentiert. |
| [#13](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/13) | test_autodj · Vier Stunden, Titelabstände, gemeinsame Interpreten und kompatible Übergänge geprüft. Lokaler Musikstream laut Projektstand getestet. Die CI prüft synthetische WAV- und MP3-Blenden. Der Rückweg über `python pilot.py up` ist in docs/AUTO-DJ.md beschrieben. |
| [#14](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/14) | test_rolling prüft Aufbau, Nachfüllen, Erhalt des Vorlaufs und leeren Pool. In 735 Live-Stichproben lag die kleinste Programmreserve bei 49 h 39 min mit 86 Zunahmen. Die vollständige 48-Stunden-Laufzeit ist separat unter #67 offen. |
| [#15](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/15) | test_rolling · Profilgrenzen 2, 9 und 18 Uhr, Wechsel bei geschütztem Vorlauf und leerer Pool geprüft. |
| [#17](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/17) | test_rolling.test_grid_and_cues · TagStudio-Raster mit erstem Beat bei 0,25 s und Serato-Cue bei 1’000 ms eingelesen. Ungültige Cue-Daten liefern eine leere Liste. |
| [#18](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/18) | Isolierter HTTP-Test der Dashboard-Steuerung mit simulierter Senderanbindung. Alle vier Profile übergeben, ungültiges Profil abgewiesen und Fehlerfälle bei fehlender Quelle, fehlendem Titel und abgelehntem Start geprüft. test_rolling prüft den Profilwechsel mit vier geschützten Titeln. Keine Änderung am laufenden Programm. |
| [#19](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/19) | test_smartmix · Impulsfolge mit 120 BPM und 150 ms Phase erkannt, Stille liefert Qualität null. |
| [#20](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/20) | test_smartmix und test_audio_analysis · Intro 5 s, Break 19–25 s, Outro 35 s sowie schwache und stille Signale geprüft. |
| [#21](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/21) | test_smartmix · Cue-Paar mit passenden Tempi, Break-Sperre und fehlender Analyse geprüft. |
| [#22](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/22) | test_smartmix · Phasenraster für 120 bis 123 BPM geprüft, 128 BPM und fehlende Analyse verworfen. Die Hörqualität wird separat in #68 geprüft. |
| [#23](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/23) | Lokaler Zusatztest mit Deck A bei 120 BPM und Deck B bei 120, 121 und 122 BPM ergab 32, 16 und 8 Beats. 128 BPM und fehlende Analyse führten zum Rückfall. |
| [#24](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/24) | Browserprüfung des grossen Players einschliesslich schmaler Ansicht laut Übergabe zu #76. test_player prüft Live-Inhalte und verweigert Verwaltungsrouten sowie das Einbetten der Vollansicht. |
| [#25](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/25) | Kompaktansicht und iFrame bei geringer Breite laut Übergabe zu #76 im Browser geprüft. test_player prüft Frame-Regeln und gesperrte Verwaltungsrouten. |
| [#26](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/26) | test_mix_audit · test_reason und test_stale_pair sowie Studio-Test 66 bestanden. 558 Titelpaare ausgewertet. |
| [#27](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/27) | test_mix_audit und test_sync_audit · 48 adaptive Paare offline und Messpunkte am Sendesignal verglichen. Unsichere Werte separat ausgewiesen. Die Korrektur bleibt in #68. |
| [#28](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/28) | test_mix_audit und test_stream_probe · Quellpegel von 48 Paaren und Stereo-Ausgang separat ausgewertet. Die Pegeloptimierung bleibt separat. |
| [#32](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/32) | test_lyrics und Studio-Test 47 · Einfacher und zeitcodierter Text, fehlende Daten, UTF-16, ungültige Zeiten und Sonderzeichen als Text geprüft. Lokaler Abgleich mit acht Liedtexten. |
| [#37](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/37) | Studio-Tests 46 und 49–51 · M3U8, Cue- und VLC-Zeiten, doppelte Titel und ungültige Pfade, URLs und Marken geprüft. |
| [#41](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/41) | Studio-Tests 70, 83 und 89 · Beide Cue-Grenzen, Dauer und gemeinsame Zeitbasis der vom Sender unabhängigen Vorschau geprüft. Lokale Hörprobe durch Markus bestätigt. |
| [#42](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/42) | Projektstand vom 22.12. und Studio-Tests 69–71 · Ungültige Grenzen gesperrt, lokale Änderung nach Neuladen und Zurücksetzen im Browser geprüft. |
| [#44](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/44) | Studio-Tests 57–58 · Überlappung und Tageswechsel in Zürich geprüft. Live-Position und Titelwechsel im Browser auf Desktop und bei 375 px kontrolliert. |
| [#45](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/45) | Studio-Tests 53–56 · Konflikte über Mitternacht und Wochenwechsel sowie beide Zeitumstellungen in Zürich geprüft. |
| [#73](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/73) | test_stream_probe · Decoderpriorität und Fehlerstufen geprüft. MP3-Dekodierung lokal und Live-Messung mit 23 ms bestätigt. |
| [#74](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/74) | test_stream_probe · Einzelmessung, Serie und Quellenwechsel geprüft. Reale Zehnerreihe mit sieben verlässlichen Werten und Median 17 ms. |
| [#76](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/76) | test_player und dokumentierte Browserprüfung auf Desktop, in schmaler Ansicht und im iFrame. Kompakte linksbündige Zeile unter den Bedienelementen durch Markus bestätigt. |
| [#77](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/77) | Studio-Tests 66–68 und test_dashboard · Getrennte Plan- und Messwerte, neutrale Darstellung unzuverlässiger Daten und Bewertung je Variante geprüft. Beatgrid und Cue-Anzeige im Browser kontrolliert. |
| [#79](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/79) | Studio-Tests 66–68 und test_mix_audit · Gründe, fehlende Daten und Bewertung nur verlässlicher Messwerte geprüft. |
| [#80](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/80) | Studio-Test 67 und test_dashboard · Nur das geordnete Titelpaar mit passenden Mixzeiten wird zugeordnet. Alte Werte ohne Nachweis bleiben unzugeordnet. |
| [#81](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/81) | test_dashboard.test_review_variants · Zwei Gründe gemeinsam gespeichert, erneutes Speichern nicht doppelt gezählt, Bewertung korrigiert und doppelte Gründe abgewiesen. |
| [#86](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/86) | test_telemetry · Sitzungen, Titelwechsel, Datenraten und Zählerrücksetzung geprüft. Live-Status im Browser kontrolliert. |
| [#88](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/88) | test_telemetry · Lokale Zuordnung und Gruppierung ohne einzelne Adressen sowie Ausschluss unbekannter und privater Adressen geprüft. |
| [#89](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/89) | Studio-Test 32 · Zahlen initial ausgeblendet und lokale Einstellung nach erneutem Laden geprüft. |
| [#91](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/91) | test_launcher · Vorhandene Server erhalten Statustabs, Wiederholung aus drei Tabs und unveränderte laufende Dienste geprüft. Wiederholter Start durch Markus bestätigt. |
| [#92](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/92) | Studio-Test 31 und Browserprüfung aller zehn Ansichten. Menü und Dashboard-Rücksprung, gemeinsames Vorhören und fixierte Kopfzeile bei 375 und 1280 px geprüft. |
| [#93](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/93) | Studio-Test 30 und Browserprüfung · Identisches SVG beim Laden und nach Stopp. Position nach Menüwechsel und auf schmalem Bildschirm geprüft. Durch Markus bestätigt. |
| [#94](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/94) | test_telemetry und Studio-Test 29 · Monatsverbrauch, Lücken, Überschreitung und getrennte Linux- und Icecast-Zähler geprüft. |
| [#97](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/97) | Studio-Test 28 und dokumentierte Browserprüfung · Tastatursteuerung, Auswahlzustände, lange Genres und schmale Darstellung geprüft. Bei fehlender Browserunterstützung öffnet die Systemliste. |
| [#100](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/100) | test_launcher · Begrenzte Wiederanlaufversuche, absichtlicher Stopp und Schutz fremder Prozesse, Messungen und Sender geprüft. |
| [#101](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/101) | test_bar_plan und Studio-Test 20 · 556 Übergänge im Prüfplan, 59 Halbtaktabweichungen bei 234 vergleichbaren Übergängen. Unsicherheit und Outro-Grenze geprüft. |
| [#103](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/103) | Studio-Tests 82, 83 und 89 · Zoom und lokale Audiouhr bei Metadatenwechsel während des Ladens geprüft. |
| [#104](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/104) | Studio-Tests 84 und 88 · 16 Sekunden Blende und acht Sekunden Nachlauf trotz frühem Metadatenwechsel geprüft. |
| [#105](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/105) | Studio-Tests 72 und 80 · Gemeinsamer Startwert von 50 % nach 0, 12 und 90 % sowie manuelle Regelung geprüft. Auch die Bibliotheksvorschau setzt beim Neustart 50 %. |
| [#106](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/106) | test_sync_audit · 48 gerenderte Übergänge in beiden Temporichtungen, 39 vollständig messbar, sechs schlechter. Anonymisierte Auswertung mit mehreren Messpunkten. |
| [#107](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/107) | test_bar_plan · Separater Prüfplan mit 556 Übergängen. Taktursprung, 255 unsichere Raster, 59 Halbtaktabweichungen und geschützte Grenzen geprüft. Keine Live-Übernahme. |
| [#108](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/108) | Studio-Tests 4 und 8–10 sowie test_bar_plan · Vier Rasterpositionen und mehrdeutige Akzente geprüft. 64 reale Übergänge ohne automatische Freigabe ausgewertet. |
| [#111](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/111) | Studio-Tests 86–87 · Fixiertes Paar behält die Beatkorrekturen über das Vorschauende, Umschalten der Hörprobe und Rückkehr zu aktuellen Live-Daten geprüft. |
| [#112](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/112) | test_live_check · Aktiver Mount ohne Titel, fehlender Mount, Statusfehler und unvollständige Protokolle getrennt geprüft. |
| [#113](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/113) | test_sync_audit und Studio-Test 26 · Fünf Messpunkte, unsichere Werte und Randabweichungen getrennt ausgewertet. |
| [#114](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/114) | Studio-Tests 23–26 und Offline-Vergleich · 24 Übergänge mit 120 Punkten. 99 beidseitig messbar, davon 98 innerhalb von 20 ms. |
| [#115](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/115) | test_stream_probe · Originalschutz, Grenzen für Dateinamen, Quelle und Nummerierung geprüft. Drei Werte in eine neue Reihe übernommen. |
| [#116](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/116) | Studio-Tests 39–40 und test_stream_probe · Alte und neue Reihen, Ziele, Zuverlässigkeit und Filter geprüft. Wechsel der Messreihe im Browser getestet. |
| [#117](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/117) | Studio-Tests 41 und 86 sowie test_dashboard · Nur vollständige historische Paare können geladen werden. Messung 3 im Inspector und Rückkehr zu Live im Browser geprüft. |
| [#118](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/118) | Studio-Tests 62–65 · Beide Basskurven auf demselben Schlag bei Drift und schnellerem sowie langsamerem Deck B in der Vorschau geprüft. |
| [#119](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/119) | test_launcher und test_dashboard · Sperre, Quellenbindung, lokaler Ursprung und sichere Fortsetzung geprüft. Wiederaufnahme der unterbrochenen Zehnerreihe im MusiCX-Terminal ab Messung 7 bestätigt. |
| [#120](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/120) | Studio-Tests 11 und 24–26 sowie test_sync_audit · Halbschläge, Einzelspitzen und mehrdeutige Signale geprüft. Die Bassphase wird getrennt vom Startversatz bewertet. |
| [#121](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/121) | Studio-Test 11 und Browserprüfung an Messung 1 · Fünf Positionen je Deck, fortlaufende Gegenschläge und unsichere Werte geprüft. |
| [#123](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/123) | Studio-Tests 72–74 · Einmaliger Start, Hintergrund, laufende Vorschau, Stopp und gesperrtes Autoplay geprüft. Direktstart durch Markus bestätigt. |
| [#126](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/126) | Studio-Tests 3 und 18 sowie test_dashboard · Getrennte Stereo-MP3-Vorschau mit vier Paaren bei 124 und 125 BPM dekodiert. Basskurven, Rückführung und klassischer Rückfall geprüft. |
| [#129](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/129) | Studio-Test 79 und test_dashboard · Übergabe der Wiedergabe zwischen zwei Browsern, Freigabe und Ablauf geprüft. Ende des Doppeltons durch Markus bestätigt. |
| [#130](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/130) | Studio-Tests 75–77 · Ladezustände am Live-Player und in der Vorschau, Abbruch und Wiedergabestart geprüft. |
| [#131](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/131) | Studio-Test 2 und dokumentierter Offline-Vergleich · Ausgabe anhand dekodierter Samples geprüft. Im untersuchten Fall sank die Abweichung von 60 auf 7 ms. Vier Paare benötigten im Schnitt 3,74 statt 2,94 CPU-Sekunden. |
| [#135](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/135) | test_teststream_clock · Fünf Live-Stichproben über zwei Titel mit −26,8 bis −13,0 ms. Übergänge und mehrdeutige Bereiche ausgeschlossen. |
| [#139](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/139) | test_stream_probe · Planbindung und zwei Anker nach der Rückführung geprüft. Derselbe Live-Mitschnitt ergab mit korrigierter Zeitbasis +0,5 statt −8,8 ms. |
| [#140](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/140) | test_live_check und test_launcher · 90-Sekunden-Grenze, Quellwechsel, ungültige Logs, Stopp und begrenzte Wiederanläufe geprüft. Der vollständige Dauertest bleibt unter #67 offen. |
| [#141](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/141) | test_launcher, test_dashboard und test_stream_probe · Prozesssperre, Wartezustand vor der ersten Messung, Doppelstart und beschädigte Messdaten geprüft. |
| [#145](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/145) | Studio-Tests 34–35 · Aufgezeichnete Bassmodi laden, lokale Änderungen zurücksetzen und zur Live-Ansicht zurückkehren. Alte Daten bleiben als Näherung erkennbar. |
| [#146](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/146) | Studio-Test 35 und test_stream_probe · Renderer-Zeitbasis, Basswechsel und Rückführung aus dem Protokoll rekonstruiert, eigene Entwürfe getrennt gehalten. |
| [#148](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/148) | Studio-Tests 36–37 und test_dashboard · Zuordnung erst nach hörbarem Wechsel, getrennte Varianten und erneute Bewertung ohne Verlust älterer Daten geprüft. |
| [#150](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/150) | Studio-Test 92 und test_dashboard · Begrenzte, fortsetzbare Sammelprüfung, Qualitätsfilter, Wiederverwendung und CSV geprüft. Lokaler Lauf über 1’610 Titel ohne Änderung der Originale oder Rotation. |
| [#152](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/152) | test_audio_analysis und test_bar_plan · Cachebindung, vier Rasterpositionen, mehrdeutige Akzente, Breaks und Outro geprüft. 14 von 16 Titeln mit nutzbarem Raster, zwei geschätzte Taktanfänge. Keine automatische Bestätigung oder Änderung am Sender. |
| [#153](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/153) | test_audio_analysis · Synthetische 8-, 16- und 32-Takt-Muster, Konflikte, Breaks und Cue-Vorrang geprüft. Kennzeichnung in Bibliothek und Studio kontrolliert. Unter 60 realen Titeln kein sicher wiederkehrendes Muster. Die Erkennung ist synthetisch belegt. |
| [#154](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/154) | test_dashboard · Sperre vor Fehlerantwort freigegeben, parallele Prüfung begrenzt. Lokale Python-Suite und Ubuntu-Prüfung des Pilotstands erfolgreich. |
| [#155](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/155) | Studio-Test 5 · Tempoverlauf, manuelle Marken, unsichere Alternativen und Stille geprüft. Zehn identische Paare vorher und nachher unverändert, auch bei 28 weiteren Paaren kein Eingriff. Die Auswahl einer besseren Alternative ist synthetisch belegt. |
| [#156](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/156) | Studio-Tests 48–51 · Anhängen, Rückgängig, mehrdeutige Titel und M3U8-Rundlauf mit präzisen Zeiten und Bassparametern geprüft. |
| [#157](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/157) | test_stream_probe und Studio-Test 39 · Stereo-Pegelfenster und Verlauf getrennt geprüft. Bei Nr. 2, 5, 7, 9 und 10 der Zehnerreihe lag der Pegel danach 5,2 bis 7,7 dB tiefer. |
| [#158](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/158) | Studio-Tests 48 und 52 · Kopie mit unabhängiger ID, erhaltenen Marken, eindeutiger Nummerierung und Rückgängig geprüft. Laufzeiten mit überlappenden Einsätzen und ungültigen Grenzen getestet. |
| [#159](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/159) | Studio-Test 6 · Kurze und lange Pegelfenster mit Takt- und Markenschutz geprüft. Zehn aufgezeichnete Paare offline verglichen. Bei Nr. 10 ergaben sich ohne Cue-Schutz vier Takte später. Die historische Metadatenlage war nur teilweise rekonstruierbar. Lokale Vergleichsansicht im Inspector vorhanden. |
| [#161](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/161) | test_smartmix · Benannte Energy-Marken, gleichzeitige manuelle Marken und alte Daten geprüft. Inspector unterscheidet Empfehlung und verbindlichen Cue. Offline-Abgleich mit den MP3-Marken und 552 Übergängen aus der Rotation, ohne die laufende Planung zu ersetzen. |
| [#162](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/162) | test_smartmix · Expliziter Decoder und Windows-Ersatz geprüft. 205 fehlende Analysen im Offline-Abbild ergänzt, 552 Übergänge verglichen. Kein Eingriff in den Sendepuffer. Der separate Hörvergleich bleibt Teil von #68. |
| [#163](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/163) | test_audio_analysis und Kataloglauf · 1’610 Dateien gelesen, 23 Header- und zwei weitere Decoderwarnungen trotz erfolgreichem Exit erneut bestätigt. Keine Originaldatei verändert. Die Warnung allein belegt keine hörbare Störung. |
| [#165](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/165) | test_tagstudio_export · Getrennte Listen mit 25 Audio- und einem Covereintrag gegen die Quelldaten geprüft. Änderungen und fremde Pfade verworfen, je Lauf neuer Ordner. |
| [#166](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/166) | test_tagstudio_export · Optionaler serieller Lauf für die 25 Audiobefunde, Position und Restdauer plausibilisiert. Unbekannte Position bleibt leer, Standardlauf ohne weiteren Decoder. |
