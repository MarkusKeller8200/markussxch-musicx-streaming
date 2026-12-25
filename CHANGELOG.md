# Changelog – MusiCX Streaming

Format angelehnt an [Keep a Changelog](https://keepachangelog.com/de/), Versionen nach
[Semantic Versioning](https://semver.org/lang/de/) (MAJOR.MINOR.PATCH). Neue Einträge kommen laufend unter
**Unveröffentlicht**; `python3 .github/blueprint/release.py set X.Y.Z --commit` macht daraus eine Version.

## [Unveröffentlicht]

## [0.4.0] – 2026-12-25

### In Kürze

Nach einer Unterbrechung kannst du den Import erneut starten. Fertige Musikdateien müssen nicht nochmals übertragen werden. Das Studio zeigt vorhandene Songtexte an. Im Hörerplayer entscheidest du pro Datei über die Freigabe.

Die Musikbibliothek bleibt sichtbar, wenn gespeicherte Prüfergebnisse beschädigt sind. Einen einzelnen fehlerhaften Eintrag kannst du über «Audio prüfen» neu berechnen. Deine MP3-Dateien bleiben unverändert.

### Technik

Blocktransfer, versionierte Analyse, optionale Compose-Ergänzungen, Messung der längsten störungsfreien Folge, feinere Zeitmessung und Offline-Vergleich der Blenden. [Testanleitung](docs/pruefung/ABNAHME-040.md).

- Importliste, ID3-Prüfung und Audioanalyse behandeln beschädigte Cache-Einträge getrennt. Bei einem nicht lesbaren SQLite-Speicher erscheint ein Hinweis in der Bibliothek (#149, #151).
- CodeQL für die automatischen Sicherheitsprüfungen auf 4.39.7 aktualisiert (#2).

### Offene Praxisprüfungen

Beim 48-Stunden-Test wechselte die Quelle einmal. Die Wiederholung und der Vergleich auf echter NAS-Hardware folgen in 0.5.0 (#67, #196, #197, #198).

## [0.3.1] – 2026-12-24

### In Kürze

Der Sendemonitor zeigt, wie lange das Programm noch reicht und ob Ersatzmusik läuft. Die Berechnung zieht übersprungene Titelanfänge ab. Beim Übergang gleicht der Sender die Lautstärke abhängig von beiden Tonspuren an.

Unter «Hilfe & Info» findest du die installierte Version, Änderungen und Lizenzen. Für einen getrennten Test kannst du die Musik auf einem Linux-Rechner vorbereiten und senden. Der Sender speichert sein Programm lokal und kann bei einem Ausfall der Planung auf Ersatzmusik wechseln.

### Technik

- Die Projektleitung hat die Softwareabnahme für #194 und #195 freigegeben. Der [Prüfplan](docs/pruefung/NAS-PILOT.md) dokumentiert die Grenzen der Testnachweise.

- Für 0.3.1 genügt der lesende Sendemonitor. NAS-Vergleich und VPS-Prüfung folgen in 0.4.0. Der 72-Stunden-Test hat das Ziel von mindestens zehn gleichzeitigen Hörern.

- Der Sendemonitor gleicht den Hauptkanal mit einer lokalen Dateisperre des verbundenen Senders ab. Der Test kontrolliert den Ersatzton über dieselbe Hörverbindung.

- [NAS-Prüfablauf](docs/pruefung/NAS-PILOT.md) mit Testtonerzeugung, Lastmessung pro Hörer und vergleichbarer Auswertung ergänzt.

- Der Linux-Test wartet nach dem Neustart auf eine Antwort der WebApp.

- Nach einem Neustart stellt der Sender die letzte Meldung erneut zu. Beim Planwechsel überspringt er direkte Wiederholungen.

- [API v1](docs/API.md), [Compose-Pilot und Lastmessung](docs/plan/STANDALONE.md) ergänzt. Der Dauerbetrieb auf Zielhardware ist noch offen.

- [Betriebskonzept](docs/KONZEPT-SELF-HOSTING.md) um eigenständige Installation, NAS-Vergleich, lokalen Ersatzsender und optionales VPS-Relay ergänzt. Die Hardwareprüfung steht aus.

- MusiCX Core mit Planung, Datenaustausch, Beispielplan und eigener Projektseite unter `core/` übernommen. Beide Projektseiten verweisen aufeinander. Die ursprünglichen Git-Stände und Diskussionen sind unter `docs/archiv/core/` gesichert (#175).

## [0.3.0] – 2026-12-23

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

## [0.2.0] – 2026-12-23

### In Kürze

MusiCX zeigt, wie genau die Beats zweier Titel zusammenpassen. Bei Änderungen an der Anzeige prüfen wir das Programm jetzt schneller. Der Langzeittest und die Hörproben laufen weiter.

### Geprüfter Umfang

Die bereits im Pilotstand enthaltenen Messungen für Taktanfang, Beatphase, Übergangszeit und Tempoanpassung sind dieser Version zugeordnet. Die Freigabe umfasst die Messwerkzeuge und die Offline-Vorschau. Sie bestätigt keine durchgehend synchronen Live-Übergänge.

### Geändert

- Die CI führt die Studio-Tests zusätzlich aus. Bei reinen Layout- und ausgewählten Dashboard-Änderungen entfällt der Docker-Audiotest (#171).
- Die CI berücksichtigt den gesamten Pull Request. Änderungen an der Mixlogik, unklare Vergleiche und manuelle Läufe behalten den vollständigen Audiotest. Für den regulären Release-PR und die Versionsänderung auf main bleibt der Audiotest ebenfalls aktiv.

### Noch offen

Der 48-Stunden-Lauf, die Windows-Abnahme und der Hörvergleich folgen in 0.3.0. Die synthetische WAV-Blende kann im Test 45 ms statt der erlaubten 40 ms erreichen (#164). Der Grenzwert bleibt unverändert.

## [0.1.0] – 2026-12-23

### In Kürze

MusiCX spielt auf dem eigenen Rechner Musik aus der lokalen Bibliothek. Der Auto-DJ plant mindestens 48 Stunden Musik voraus und ergänzt den Plan laufend. Im Dashboard lassen sich der Sender prüfen und Übergänge vorhören.

### Umfang des lokalen Piloten

Die 48 Stunden bezeichnen die Programmreserve. Der Nachweis über 48 Stunden ununterbrochenen Betrieb und der vollständige Windows-Start- und Stopptest folgen in 0.2.0 (#67, #85, #90). Die Installation ist für den lokalen Betrieb bestimmt. Die enthaltenen Vorschaufunktionen haben eigene Abnahmen in späteren Meilensteinen.

### Geändert und behoben

- Neustartanforderungen verwenden feste Dateien für Dashboard und Player (#167).
- Die Streammessung unterscheidet Pegelsprünge von kurzen Senken. DJ-Sets lassen sich mit eigenen Startzeiten kopieren (#157, #158).
- Auto-DJ und Inspector vergleichen spätere Einstiege. Energy-Marken dienen als Empfehlung. Die Offline-Analyse verwendet die gemeinsame FFmpeg-Auswahl (#159–162).
- Die Bibliothek trennt MP3-Decoderwarnungen von Coverfehlern. Lokale TagStudio-Prüflisten können den ersten Decoderstopp ausweisen (#163, #165, #166).

### Weitere Änderungen am Pilotstand

- Bibliotheksauswahl an DJ-Sets anhängen, Mixmarken und Effekte als MusiCX-M3U8 sichern und lokale Liedtexte beim Vorhören anzeigen (#156, #32).

- Pegelunterschiede bei gleichwertigen Mixpunkten berücksichtigen, ohne das Sendesignal zu verstärken (#155).

- Core-Revisionen vor der Aktivierung lokal prüfen, Ersatzrotation mit synthetischen MP3s simulieren und markierte Gesangsüberschneidungen beim adaptiven Mix berücksichtigen (#9, #10, #29).

- Abschnittswechsel abseits der Eins bei der Phrasenschätzung getrennt behandeln und konkurrierende Muster verwerfen (#153).

- Sperren vor Fehlerantworten bei MP3-Import, ID3- und Audioanalyse freigeben (#154).

- Phrasen über 8, 16 und 32 Takte für den Auto-DJ schätzen und Pegelsprünge am dekodierten Stream im Messverlauf kennzeichnen (#153, #28).

- Auto-DJ nutzt stabile Bibliotheksanalysen und schätzt die Takt-Eins aus Bassakzenten und Abschnittswechseln (#152).

- Audio beim MP3-Import und auf Wunsch in der Bibliothek lokal analysieren. Intro, Outro und Beatphase als Schätzungen anzeigen (#151).

- ID3-Qualität filtern, offene Titel in kleinen Gruppen prüfen und TagStudio-Korrekturlisten als CSV exportieren (#150).

- Lokale MP3-Uploads mit Qualitätsampel, TagStudio-Hinweisen und Duplikatprüfung in der Bibliothek (#149).

- Hörbewertungen mit Startversatz und Beatphase der Messung speichern und auffällige Fälle zum Nachhören markieren (#148).

- Beatphase bei Basswechseln an fünf Positionen vor dem EQ im Messverlauf prüfen (#147).

- Basspunkt und Tempoverlauf im Messprotokoll speichern und beim Vorhören im Inspector rekonstruieren (#146).

- Mix Inspector übernimmt die Blendenart aus dem Messverlauf und stellt sie auf Wunsch wieder her (#145).

- Im Studio Blendenarten nach absoluter Startabweichung vergleichen und gezielt filtern (#144).

- Messverlauf im Studio mit grafischem Startversatz, grösster Abweichung und Übergangsart (#143).

- Veralteten Windows-Dauertest separat wiederherstellen, ohne den Sender zu unterbrechen (#142).

- Beatmessung erkennt parallele Starts über verschiedene Windows-Profile im selben Messordner und zeigt das Warten auf den ersten Wert an (#141).

- Der Windows-Watchdog kann den verwalteten Dauertest nach einem Prozessabbruch fortsetzen. Bei einem Quellenwechsel oder einer zu langen Lücke beginnt eine neue Reihe (#140).

- Beatmessung am adaptiven Hauptstream berücksichtigt reale Mixpunkte und die Rückkehr zum Originaltempo (#139).

- Dauertest mit Quellenkennung, Fortschritt und Fehlwerten im Monitoring sowie Statusabfrage per CLI (#137).
- Optionaler Windows-Start für den adaptiven Hauptstream, Schutz gegen Doppelstart und begrenzte Wiederanlaufversuche (#138).

- Optionale Übernahme des Testsenders am Hauptmount mit separater Icecast-Probe und Liquidsoap als Ersatzquelle (#136).

- Die Spielzeit des Testsenders lässt sich mit zwei Audiostellen des empfangenen MP3-Streams prüfen (#135).

- Now Playing und Mix Inspector folgen dem ausgewählten Stream mit eigener Testsender-Zeitachse und Pufferabgleich (#134).

- Monitoring mit Übergangsqualität, Fehlerraten und CPU-Verlauf des Testsenders (#132). Bevorzugtes Vorhören des Testsenders pro Browser (#133).

- MP3-Zeitstempellücken beim Zuschnitt kompensieren und Basswechsel im Testsender und MP3-Test nach der Tempoanpassung prüfen (#131).

- Ladeanzeige am Miniplayer und an Vorhörbuttons während Verbindungsaufbau, Puffern und Mixvorbereitung (#130).

- Doppelte automatische Live-Wiedergabe in verschiedenen Dashboard-Browsern verhindern und manuelle Übernahme ermöglichen (#129).

- Lokaler paralleler Teststream mit A/B-Hörproben, Bewertungen, Beatmessung und Ressourcenanzeige im Live-Studio (#127).

- MP3-Hörprobe aus dem Sendepuffer mit Stereo-Basswechsel, Tempoanpassung und klassischer Ersatzblende unter Admin (#126).

- Auto-DJ im Studio mit adaptivem Basswechsel, klassischer Rückfalloption, Hörbewertungen und Admin-Einstellung vorhören (#125).

- Studio vergleicht lokale Sync-Varianten und bietet geeignete Mixpunkte zur Hörkontrolle an (#124).

- Automatisches Live-Vorhören auf Dashboard und Live Studio mit 50 % Startlautstärke und Hinweis bei blockierter Wiedergabe (#123).

- Bassphase je Deck visualisiert und alternative Mixpunkte in ganzen Takten für die lokale Sync-Hörprobe ergänzt (#121, #122).

- Unterbrochene Beatmessungen im lokalen Studio fortsetzen (#119). Offline-Prüfung auf wiederholten Versatz um einen halben Beat pro Deck (#120).

- Messverlauf mit Fortschritt und Filter, lokale Rekonstruktion von Übergängen und driftkorrigierter Basswechsel in der Sync-Hörprobe (#116, #117, #118).

- Live-Messreihen mit geprüftem Quellstart fortsetzen und unklare Titelwechsel überspringen (#115).

- Mix Inspector schätzt den Versatz vor der Sync-Hörprobe an fünf Stellen und weist auf unklare Bereiche hin (#114).

- Dauertest unterscheidet fehlende Titelzuordnung und Streamstatus (#112). Offline-Prüfung misst Sync an fünf Stellen (#113).

- Mix Inspector hält ein Titelpaar auf Wunsch für wiederholte Hörvergleiche fest (#111).

- MP3-Vorabtest für eingebettete Daten ohne Dateinamen, Projekt oder Cache als Ersatzquelle (#110).

- Akzente im 4/4-Takt prüfen, Unsicherheit anzeigen und die Eins für beide Decks getrennt vorhören (#108).

- Sendepuffer separat auf ganze Takte neu berechnen und relative Halbtaktversätze ausweisen (#107).

- Offline-Audiovergleich für schnellere und langsamere Folgetitel mit dem Studio-Renderer und separater Bassphasenmessung (#106).

- 22.12.2026 · #105 — Jeder neue Vorhörstart setzt den lokalen Regler auf 50 %. Laufende Wiedergabe bleibt regelbar, Set-Pause behält den gewählten Wert.

- 22.12.2026 · #103/#104 — Mix Inspector bindet die Hörprobe an die lokale Audioausgabe und hält beide Decks beim Live-Wechsel bis zum Fensterrand. Live-Zeit bleibt geschätzt. 44 Studio-Tests erfolgreich.

- 22.12.2026 · #101/#102 — Studio mit separater Sync-Hörprobe. Taktursprung, Deck-B-Korrektur, lokale Bassimpulse und tonhöhenschonende Tempoanpassung mit sanfter Rückkehr. Hörvergleich und Übertragung auf den Sender offen, Dauertest unverändert.

- 22.12.2026 · #68 — Ab der nächsten Messreihe deckweise Ersatzmesspunkte und Ablehnungsgrund im JSONL. Zwei eindeutige Treffer pro Deck und maximal 5 ms Abweichung bleiben Pflicht. Laufende Messung unverändert.

- 22.12.2026 · #99/#100 — Lokaler Admin-Neustart mit separatem Watchdog für verwaltete Dashboard- und Player-Prozesse. Aktivierung über Restart-Dashboard.cmd, danach lokalen Neustart und Ausfall prüfen. Kein Senderneustart.

- 22.12.2026 · #98 — Systeminformationen im Monitoring. Für ältere Dienste Restart-Dashboard.cmd einmal ausführen. Sender und Messungen bleiben aktiv.

- 22.12.2026 · #97 — Einheitliche Dropdowns im Dashboard. Auswahl per Tastatur, lange Genres und schmale Ansichten im Browser geprüft. Browser ohne anpassbare Auswahllisten verwenden beim Öffnen die Systemdarstellung.

- 22.12.2026 · #94–96 — Monatsbudget mit Zählrichtung, Verkehrsvolumen je Zeitraum und gesamt, Systemtyp und Kerne. Dashboard-Dienst für serverseitige Speicherung neu starten. Vorschau und Balken lokal geprüft, Linux-VPS noch offen.

- 22.12.2026 · #93 — Miniplayer verwendet ab dem Laden dieselbe zentrierte Grafik wie nach dem Stoppen. Im Browser bei Menüwechsel und auf schmalem Bildschirm geprüft.

- 22.12.2026 · #92 — Getrennte Menüansichten mit fixierter Kopfzeile und gemeinsamem Miniplayer. Alle zehn Ansichten, stummes Vorhören und Dashboard-Rücksprung lokal geprüft. Kopfzeile bleibt bei 375 und 1280 Pixel Breite sichtbar.

- 22.12.2026 · #91 — Wiederholter Start prüft den Smart-Stream, Dienste und Messprozesse. Vorhandene Dienste ohne eigenen Tab erhalten Statusanzeigen im selben Terminalfenster. 14 lokale Startertests bestanden.

- 22.12.2026 · #90 — Windows-Starter mit fünf CMD-Tabs und automatischem Dashboard-Aufruf. CMD-Aufrufe isoliert geprüft. Sichtbare Tabs und Docker-Start im Benutzerkonto noch zu prüfen.

- 22.12.2026 · #86–89 — Monitoring mit Stream- und Titelverlauf, Datenraten, Ressourcen und lokaler Herkunftskarte. Pegelzahlen optional. Live-Status und Pegelschalter im Browser geprüft. Dashboard und Player für die neuen Messdaten separat neu starten, Sender weiterlaufen lassen.

- 22.12.2026 · #85 — Windows-Start und -Stopp per Doppelklick. Isolierter Prozesslauf mit simuliertem Sender geprüft, echter Docker-Start noch offen.

- DJ-Sets auf der Zeitachse bearbeiten, Übergangspresets anwenden und das ganze Set lokal vorhören (#82–84).

- DJ-Sets aus M3U und M3U8 importieren, lokal bearbeiten, vorhören und mit Mixmarken im Wochenplan eintragen (#37–39).

- Lokaler Wochenplan mit Musikprofilen, DJ-Sets, Konfliktprüfung und Schweizer Zeitumstellung (#45).

- Sendeplan mit zwei Decks, grafischen Überblendungen, Live-Position, Zoom und verschiebbaren Blöcken im lokalen Entwurf (#44).

- Warteschlange als lokaler Entwurf mit geschützten Plätzen, Bibliothekssuche, Rückgängig und Übergangsvorschau (#43).

- Timingampel, Blendenbegründung, Zuordnung neuer Messungen und auswertbare Hörbewertungen pro Mixvariante (#79, #80, #81).

- Mix Inspector mit Beat- und Cue-Anzeige, Hörbewertung, Messwerten, Basswechsel und unabhängiger Basssteuerung (#77, #78).

- Mixpunkte und Blende im Live Studio lokal je Titelpaar anpassen, vorhören und zurücksetzen (#42).

- Live Studio mit unabhängigem MP3-Pegel, Mix Inspector, Zoom und lokaler Stereovorschau (#34, #40, #41).

- Zeitangaben im Hörerplayer und iFrame kompakt unter der Steuerung platziert (#76).

- MusiCX Smart startet die Blende spätestens am benannten Outro-Cue oder am plausiblen analysierten Outro. Das gilt auch für die viersekündige Standardblende (#75).

- Dashboard, Player und iFrame zeigen Trackzeiten und den nächsten Mixbeginn (#30, #31). Automatische Messreihe für adaptive Übergänge (#74).

- Stream-Probe unterscheidet Fehler bei Icecast, lokalen Dateien und FFmpeg und unterstützt Windows mit DJOID und WindowsApps-Alias (#73).

- Lokale Messung eines adaptiven Wechsels mit `python stream_probe.py` vergleicht beide Quellaufnahmen mit dem MP3-Ausgang (#68).

- Vier MP3-Wechsel im isolierten Pilot-Test vergleichen den unveränderten Einstieg mit einer Cue-Verschiebung von 20 ms (#68).

- Pilot-Test misst mit markierten WAV- und MP3-Quellen den zeitlichen Versatz beider Decks im Icecast-Ausgang (#68).

- Offline-Vergleich kürzerer Blenden und alternativer Einstiege ohne Änderung des Sendeplans (#68).

- Auto-DJ erklärt Standardblenden. Lokale Prüfwerkzeuge für Beatphase, Quellpegel und 48 Stunden Programmreserve ergänzt (#26–28, #67).

- Separater Live-Player mit aktuellem Cover, Visualisierung, Kopierfunktion und einbettbarer Kompaktansicht (#24, #25).

- Smart-Modus mit Audioanalyse, optionalem TagStudioSX-Cache, dynamischen Übergängen und Vorschau (#19–23).

- Radio mit laufend ergänztem 48-Stunden-Puffer, Tagesprofilen, Pegelregelung, Beatgrid- und Cue-Anzeige sowie Profilwahl im Dashboard (#14–18).

- Auto-DJ mit harmonischer Vier-Stunden-Rotation, vier Sekunden Überblendung und drei Folgetiteln im Dashboard (#13).

- Lokale MP3-Bibliothek mit ID3-Import, Cover, Camelot-Normalisierung, Filtern und Audio-Vorschau (#12).

- Lokales Dashboard mit Verbindungsstatus, MP3-Vorhören und Stereopegeln (#11).

- Interner MP3-Teststream mit synthetischem Signal und automatischer Audioprüfung (#7).

- Projektseite für MusiCX Streaming mit GitHub Pages und automatischem Einstellungsbericht (#1).
