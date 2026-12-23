# MusiCX Streaming · Versionsplanung

Stand 23.12.2026. Die [GitHub-Meilensteine](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestones) zeigen den aktuellen Umfang und Fortschritt. Die bisherigen Phasen bleiben als fachliche Orientierung in den Issue-Titeln erhalten. Die Version bestimmt die Reihenfolge der Abnahme. Bereits implementierte Funktionen späterer Versionen können auf dem Pilotbranch vorhanden sein.

| Zielversion | Schwerpunkt |
| --- | --- |
| [0.1.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/4) | Sendeplan und Ersatzrotation |
| [0.2.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/5) | Adaptive Engine und Beatmatching |
| [0.3.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/11) | Dashboard, Player und Live-Studio |
| [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) | Musikbibliothek, Audioanalyse und TagStudio |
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

## Erste Abnahme

Für 0.1.0 zuerst den lokalen Sendeplan, Ersatzrotation, Nachfüllung und den vollständigen 48-Stunden-Test prüfen. Die Untersuchung des Beatversatzes liegt in 0.1.0, die Korrektur und der Hörvergleich der adaptiven Engine in 0.2.0. Die weitere Optimierung der Mixpunkte folgt mit 0.5.0.

## Technischer Prüfnachweis vom 23.12.2026

Geprüft auf dem [Pilotstand cd73616](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/commit/cd7361684ebba1c969f6268e31d57e3cdab6afe7). Lokal bestanden 181 Python-Tests mit `python -B -m unittest discover -s tests -v` und 92 Studio-Tests mit `node --test tests/studio.test.cjs`. Die Testnummern beziehen sich auf diesen Stand. Ergänzend gelten die in der [Übergabe](../UEBERGABE.md) und den Issues festgehaltenen Messungen und Hörproben. Die Projektleitung hat die Schliessung nachweislich erledigter Issues beauftragt. Der laufende 48-Stunden-Test und eine Release-Freigabe sind davon unabhängig.

| Issue | Geprüfter Umfang |
| --- | --- |
| [#9](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/9) | test_local_playout · Vertrag, Prüfsummen und atomare Ablehnung einer beschädigten Revision. |
| [#10](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/10) | test_local_playout · 48 Stunden offline mit Sperren, Neustart und Rückkehr simuliert. Der echte Dauertest bleibt separat in #67. |
| [#15](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/15) | test_rolling · Profilgrenzen 2, 9 und 18 Uhr, Wechsel bei geschütztem Vorlauf und leerer Pool geprüft. |
| [#19](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/19) | test_smartmix · Impulsfolge mit 120 BPM und 150 ms Phase erkannt, Stille liefert Qualität null. |
| [#20](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/20) | test_smartmix und test_audio_analysis · Intro 5 s, Break 19–25 s, Outro 35 s sowie schwache und stille Signale geprüft. |
| [#21](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/21) | test_smartmix · Cue-Paar mit passenden Tempi, Break-Sperre und fehlender Analyse geprüft. |
| [#22](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/22) | test_smartmix · Phasenraster für 120 bis 123 BPM geprüft, 128 BPM und fehlende Analyse verworfen. Die Hörqualität wird separat in #68 geprüft. |
| [#26](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/26) | test_mix_audit · test_reason und test_stale_pair sowie Studio-Test 66 bestanden. 558 Titelpaare ausgewertet. |
| [#27](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/27) | test_mix_audit und test_sync_audit · 48 adaptive Paare offline und Messpunkte am Sendesignal verglichen. Unsichere Werte separat ausgewiesen. Die Korrektur bleibt in #68. |
| [#28](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/28) | test_mix_audit und test_stream_probe · Quellpegel von 48 Paaren und Stereo-Ausgang separat ausgewertet. Die Pegeloptimierung bleibt separat. |
| [#37](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/37) | Studio-Tests 46 und 49–51 · M3U8, Cue- und VLC-Zeiten, doppelte Titel und ungültige Pfade, URLs und Marken geprüft. |
| [#45](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/45) | Studio-Tests 53–56 · Konflikte über Mitternacht und Wochenwechsel sowie beide Zeitumstellungen in Zürich geprüft. |
| [#73](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/73) | test_stream_probe · Decoderpriorität und Fehlerstufen geprüft. MP3-Dekodierung lokal und Live-Messung mit 23 ms bestätigt. |
| [#74](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/74) | test_stream_probe · Einzelmessung, Serie und Quellenwechsel geprüft. Reale Zehnerreihe mit sieben verlässlichen Werten und Median 17 ms. |
| [#79](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/79) | Studio-Tests 66–68 und test_mix_audit · Gründe, fehlende Daten und Bewertung nur verlässlicher Messwerte geprüft. |
| [#80](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/80) | Studio-Test 67 und test_dashboard · Nur das geordnete Titelpaar mit passenden Mixzeiten wird zugeordnet. Alte Werte ohne Nachweis bleiben unzugeordnet. |
| [#88](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/88) | test_telemetry · Lokale Zuordnung und Gruppierung ohne einzelne Adressen sowie Ausschluss unbekannter und privater Adressen geprüft. |
| [#89](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/89) | Studio-Test 32 · Zahlen initial ausgeblendet und lokale Einstellung nach erneutem Laden geprüft. |
| [#91](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/91) | test_launcher · Vorhandene Server erhalten Statustabs, Wiederholung aus drei Tabs und unveränderte laufende Dienste geprüft. Wiederholter Start durch Markus bestätigt. |
| [#94](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/94) | test_telemetry und Studio-Test 29 · Monatsverbrauch, Lücken, Überschreitung und getrennte Linux- und Icecast-Zähler geprüft. |
| [#100](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/100) | test_launcher · Begrenzte Wiederanlaufversuche, absichtlicher Stopp und Schutz fremder Prozesse, Messungen und Sender geprüft. |
| [#101](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/101) | test_bar_plan und Studio-Test 20 · 556 Übergänge im Prüfplan, 59 Halbtaktabweichungen bei 234 vergleichbaren Übergängen. Unsicherheit und Outro-Grenze geprüft. |
| [#103](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/103) | Studio-Tests 82, 83 und 89 · Zoom und lokale Audiouhr bei Metadatenwechsel während des Ladens geprüft. |
| [#104](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/104) | Studio-Tests 84 und 88 · 16 Sekunden Blende und acht Sekunden Nachlauf trotz frühem Metadatenwechsel geprüft. |
| [#106](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/106) | test_sync_audit · 48 gerenderte Übergänge in beiden Temporichtungen, 39 vollständig messbar, sechs schlechter. Anonymisierte Auswertung mit mehreren Messpunkten. |
| [#107](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/107) | test_bar_plan · Separater Prüfplan mit 556 Übergängen. Taktursprung, 255 unsichere Raster, 59 Halbtaktabweichungen und geschützte Grenzen geprüft. Keine Live-Übernahme. |
| [#108](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/108) | Studio-Tests 4 und 8–10 sowie test_bar_plan · Vier Rasterpositionen und mehrdeutige Akzente geprüft. 64 reale Übergänge ohne automatische Freigabe ausgewertet. |
| [#112](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/112) | test_live_check · Aktiver Mount ohne Titel, fehlender Mount, Statusfehler und unvollständige Protokolle getrennt geprüft. |
| [#113](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/113) | test_sync_audit und Studio-Test 26 · Fünf Messpunkte, unsichere Werte und Randabweichungen getrennt ausgewertet. |
| [#114](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/114) | Studio-Tests 23–26 und Offline-Vergleich · 24 Übergänge mit 120 Punkten. 99 beidseitig messbar, davon 98 innerhalb von 20 ms. |
| [#115](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/115) | test_stream_probe · Originalschutz, Grenzen für Dateinamen, Quelle und Nummerierung geprüft. Drei Werte in eine neue Reihe übernommen. |
| [#118](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/118) | Studio-Tests 62–65 · Beide Basskurven auf demselben Schlag bei Drift und schnellerem sowie langsamerem Deck B in der Vorschau geprüft. |
| [#120](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/120) | Studio-Tests 11 und 24–26 sowie test_sync_audit · Halbschläge, Einzelspitzen und mehrdeutige Signale geprüft. Die Bassphase wird getrennt vom Startversatz bewertet. |
| [#121](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/121) | Studio-Test 11 und Browserprüfung an Messung 1 · Fünf Positionen je Deck, fortlaufende Gegenschläge und unsichere Werte geprüft. |
| [#123](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/123) | Studio-Tests 72–74 · Einmaliger Start, Hintergrund, laufende Vorschau, Stopp und gesperrtes Autoplay geprüft. Direktstart durch Markus bestätigt. |
| [#129](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/129) | Studio-Test 79 und test_dashboard · Übergabe der Wiedergabe zwischen zwei Browsern, Freigabe und Ablauf geprüft. Ende des Doppeltons durch Markus bestätigt. |
| [#130](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/130) | Studio-Tests 75–77 · Ladezustände am Live-Player und in der Vorschau, Abbruch und Wiedergabestart geprüft. |
| [#135](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/135) | test_teststream_clock · Fünf Live-Stichproben über zwei Titel mit −26,8 bis −13,0 ms. Übergänge und mehrdeutige Bereiche ausgeschlossen. |
| [#139](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/139) | test_stream_probe · Planbindung und zwei Anker nach der Rückführung geprüft. Derselbe Live-Mitschnitt ergab mit korrigierter Zeitbasis +0,5 statt −8,8 ms. |
| [#141](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/141) | test_launcher, test_dashboard und test_stream_probe · Prozesssperre, Wartezustand vor der ersten Messung, Doppelstart und beschädigte Messdaten geprüft. |
| [#145](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/145) | Studio-Tests 34–35 · Aufgezeichnete Bassmodi laden, lokale Änderungen zurücksetzen und zur Live-Ansicht zurückkehren. Alte Daten bleiben als Näherung erkennbar. |
| [#146](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/146) | Studio-Test 35 und test_stream_probe · Renderer-Zeitbasis, Basswechsel und Rückführung aus dem Protokoll rekonstruiert, eigene Entwürfe getrennt gehalten. |
| [#148](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/148) | Studio-Tests 36–37 und test_dashboard · Zuordnung erst nach hörbarem Wechsel, getrennte Varianten und erneute Bewertung ohne Verlust älterer Daten geprüft. |
| [#154](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/154) | test_dashboard · Sperre vor Fehlerantwort freigegeben, parallele Prüfung begrenzt. Lokale Python-Suite und Ubuntu-Prüfung des Pilotstands erfolgreich. |
| [#156](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/156) | Studio-Tests 48–51 · Anhängen, Rückgängig, mehrdeutige Titel und M3U8-Rundlauf mit präzisen Zeiten und Bassparametern geprüft. |
| [#157](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/157) | test_stream_probe und Studio-Test 39 · Stereo-Pegelfenster und Verlauf getrennt geprüft. Bei Nr. 2, 5, 7, 9 und 10 der Zehnerreihe lag der Pegel danach 5,2 bis 7,7 dB tiefer. |
| [#162](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/162) | test_smartmix · Expliziter Decoder und Windows-Ersatz geprüft. 205 fehlende Analysen im Offline-Abbild ergänzt, 552 Übergänge verglichen. Kein Eingriff in den Sendepuffer. Der separate Hörvergleich bleibt Teil von #68. |
| [#163](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/163) | test_audio_analysis und Kataloglauf · 1’610 Dateien gelesen, 23 Header- und zwei weitere Decoderwarnungen trotz erfolgreichem Exit erneut bestätigt. Keine Originaldatei verändert. Die Warnung allein belegt keine hörbare Störung. |
| [#165](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/165) | test_tagstudio_export · Getrennte Listen mit 25 Audio- und einem Covereintrag gegen die Quelldaten geprüft. Änderungen und fremde Pfade verworfen, je Lauf neuer Ordner. |
| [#166](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/166) | test_tagstudio_export · Optionaler serieller Lauf für die 25 Audiobefunde, Position und Restdauer plausibilisiert. Unbekannte Position bleibt leer, Standardlauf ohne weiteren Decoder. |
