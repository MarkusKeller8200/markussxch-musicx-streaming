# Changelog – MusiCX Streaming

Format angelehnt an [Keep a Changelog](https://keepachangelog.com/de/), Versionen nach
[Semantic Versioning](https://semver.org/lang/de/) (MAJOR.MINOR.PATCH). Neue Einträge kommen laufend unter
**Unveröffentlicht**; `python3 .github/blueprint/release.py set X.Y.Z --commit` macht daraus eine Version.

## [Unveröffentlicht]

### Hinzugefügt

- Neue Betriebstests prüfen Stillealarm, Programmreserve und Wiederherstellung einer verschlüsselten Testsicherung. [#206](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/206)
- Der isolierte Docker-Test prüft 1, 10, 50 und 100 Hörer, die Ablehnung des 101. Hörers und den Zugriff auf den Monitor. [#205](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/205)
- Der NAS-Auto-DJ plant bis zu 96 Stunden im Voraus. Bei kurzen Titeln erneuert er den Plan früher, damit möglichst 48 Stunden übrig bleiben. [#300](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/300)
- Der NAS-Test prüft die Zwischenpläne mit 20 und 40 Titeln und die Übergabe aller 45 Testtitel an den Auto-DJ. [#291](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/291) · [#289](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/289)
- Der Player erkennt, wenn die Musik beim Puffern stehen bleibt. Nach einem Netzwechsel lädt er den aktuellen Titel neu. [Releaseplan](docs/plan/RELEASEPLAN-010-011.md) · [#64](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/64), [#63](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/63)
- [DS918+ mit HTTPS](docs/pruefung/DS918-HTTPS.md) · Installation, Netzwerkkonfiguration, Wiederanlauf und Hörtest. [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284), [#62](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/62)
- Auf der Synology startet die erste Musikrotation ab 20 geprüften, gültigen Titeln. Der Import läuft weiter. [#291](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/291)
- Der Synology-Download `docker-compose.yml` startet den Sender, prüft neue MP3s und zeigt den Fortschritt im Sendemonitor. [#289](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/289)
- Nach einem stabilen Release prüft GitHub die Images und lädt sie als app-, icecast- und reserve-Tags mit Versionsnummer nach make8180/musicxtream. [#287](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/287)
- Das DS918-Importpaket enthält alle drei Images für sieben Dienste. Ein lokaler Build entfällt. [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284)
- Die DS918+ erhält ein lokales Docker-Startskript. Bitrate und Auto-DJ lassen sich einstellen. [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284), [#202](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/202)
- Der lokale Einrichtungsassistent prüft Musikordner und Speicher, setzt abgebrochene Eingaben fort und schützt das erste Administratorkonto mit einem Einmalcode. [#202](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/202)
- Die Einbettung lässt sich in voller Breite, mit 375 und mit 320 Pixeln prüfen. Nach Netzverlust verbindet sich der Player wieder, wenn die Wiedergabe zuvor aktiv war. Unterstützte Geräte zeigen Titel und Interpret am Sperrbildschirm. [#63](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/63), [#64](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/64)
- Der Wiederherstellungstest prüft Version und Datenbankschema vor dem Update. Nach einer inkompatiblen Änderung an einer Testkopie funktionieren Anmeldung und Planung mit der ursprünglichen Version wieder. [#203](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/203)
- Der isolierte Sendertest prüft die Rückkehr zum bisherigen Container nach einem MP3-Decodierfehler. Zwei Testhörer messen Datenlücken und Stille. [#203](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/203)
- Das Studioportal lässt sich vor einem Update in einem neuen Ordner wiederherstellen. Das Werkzeug prüft Version, Datenbank und Prüfsummen. [#66](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/66), [#203](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/203)
- Der HTTPS-Test prüft, dass anonyme Steuerbefehle am Portal und am Player scheitern. [#65](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/65)
- Der Player plant vier Verbindungen für Quellen und Monitoring ein und weist zusätzliche Hörer bei voller Belegung ab. [#205](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/205)
- Der Standalone-Test prüft die Planrevision nach einem Neustart und den Monitor bei voller Player-Belegung. [#61](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/61), [#206](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/206)
- Die sieben Standalone-Images lassen sich für Linux auf x86-64 als geprüftes Paket übertragen. [#201](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/201)

### Geändert

- Das Protokoll des Senders nennt den Grund, wenn eine DJ-Session endet oder scheitert.

## [0.9.0] – 2026-12-30

### In Kürze

Im Live Studio kannst du eine Ansage für den nächsten Titel schreiben und mit einer Stimme deines Geräts anhören. Auch Wetter, Nachrichten und Uhrzeit kannst du testen. Nur du hörst die Probe. In der Warteschlange kannst du dir Lieder zu einem Thema vorschlagen lassen. Du kannst die Reihenfolge ändern und Lieder entfernen. Erst wenn du die Auswahl übernimmst, ändert sich dein Entwurf.

### Hinzugefügt

- Das Live Studio schlägt eine Ansage mit Titel und Interpret vor. Du kannst den Text ändern, prüfen und nach der Freigabe speichern. [#52](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/52), [#53](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/53)
- Die Vorschau schätzt, ob die Ansage nach der Blende noch vor dem Gesang endet. [#53](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/53)
- Für jede Sendung kannst du eine lokale Stimme auswählen und vorhören. [#54](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/54)
- Wetter und Nachrichten trägst du selbst ein. Das Studio prüft den Datenstand und verlangt bei Nachrichten die Bestätigung der Quelle. [#55](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/55), [#56](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/56)
- Für Zeitansagen wählst du die Zeitzone und den Start. Verspätete Ansagen entfallen. [#57](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/57)
- Die Musikredaktion schlägt Titel nach Thema und auf Wunsch nach Tempo vor. Du kannst die Reihenfolge und die Abstände zwischen gleichen Interpreten prüfen. [#58](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/58), [#60](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/60)
- Das Studio vergleicht Messwerte eines Übergangs mit ähnlichen Hörbewertungen und kennzeichnet unsichere Ergebnisse. [#59](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/59)

### Behoben

- Der Nachrichtentest vergleicht die angezeigte Quellenadresse exakt. [#277](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/277)

## [0.8.0] – 2026-12-28

### In Kürze

Im Live Studio kannst du eine Ansage über der laufenden Musik testen. Du bestimmst, wie leise die Musik dabei wird. Nur du hörst die Probe. Im lokalen Testbetrieb kannst du eine DJ-Sendung starten oder eine freigegebene Quelle einplanen. Vor dem Wechsel und bei der Rückkehr spielt je eine Ansage. Die öffentliche Ausstrahlung bleibt gesperrt.

### Sicherheit

- Der Sender ruft Fremdstreams nur mit TLS 1.2 oder neuer ab. [#267](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/267)
- Die Audioplayer verwenden nur geprüfte Medienkennungen in lokalen URLs und haben feste Beschriftungen. Jingle-Titel erscheinen nur als Text. [#254](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/254)
- Beim Einrichten bleibt das Sendepasswort verborgen. Der Sender prüft es mit scrypt. Richte DJ-Profile aus der ersten Testversion neu ein. [#247](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/247) [#248](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/248)
- Die lokale HTTPS-Teststation verlangt TLS 1.3 und prüft die ausgehandelte Version. [#256](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/256)

### Hinzugefügt

- Im Live Studio kannst du Start und Rückkehr über der laufenden Musik hören und die Musik dabei leiser stellen. Nur du hörst die Probe. [#270](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/270)
- Ein Hörtest prüft die Reihenfolge von Musik, Startansage, DJ-Ton, Rückkehransage und Musik auf einer einzigen HTTPS-Verbindung. [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261)
- Neue Tests prüfen die DJ-Anleitung und ob die Musik nach einem Verbindungsabbruch oder dem Zeitlimit wieder normal laut ist. [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261) · [#264](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/264) · [#265](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/265)
- Im lokalen Pilotbetrieb kannst du die automatische Wiedergabe freigegebener Sendungen einschalten. Fehlt beim Start der Ton, läuft die eigene Musik weiter. [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251)
- Du kannst die Ansagen für eine spontane DJ-Session vorhören und als Standard speichern. Du bestimmst, wie leise die Musik unter den Ansagen läuft. [#265](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/265)
- Im Live Studio findest du eine Kurzanleitung für Mixxx und VirtualDJ. Für spontane Sessions kannst du zwei Ansagen aus einem gemeinsamen Ordner wählen. [#264](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/264)
- Das Menü links braucht weniger Platz. Alle 13 Einträge des lokalen Dashboards passen bei 1280 × 720 ins Fenster. [#260](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/260)
- Admins können im optionalen Pilotmodul eine spontane DJ-Session starten und beenden. Vor und nach der Übernahme spielt eine eigene Ansage. [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261)
- Admins können einen Pilotplan freigeben und zurückziehen. Das Portal erstellt dafür WAV-Kopien der Jingles. [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251)
- Der Testsender wählt den nächsten freigegebenen Termin nach der Zürcher Uhrzeit und liest beide Jingles aus WAV-Dateien. [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251)
- Der Labortest liest einen gespeicherten Sendetermin und protokolliert Ausfälle. Nach einem Neustart wird derselbe Termin am selben Tag übersprungen. [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251)
- Unter «Live-Eingänge» kannst du mit drei Prüftönen testen, ob dein DJ-Programm im Hörerstream ankommt. [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71) [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72) [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128)
- Der lokale DJ-Eingang reicht den Ton an den abgeschirmten Sender weiter. Der Test prüft beide Eingangsarten am selben Hörerstream. [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71) [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72)
- Eine eigene HTTPS-Testquelle prüft die automatische Rückkehr bei Verbindungsabbruch. [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251)
- Fremdstreams lassen sich mit Start, Ende, freigegebener URL und zwei Pflicht-Jingles als Entwurf planen. [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251)
- Die Prüfung der persönlichen DJ-Hilfe erkennt veraltete Profile nach einer Änderung. [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128)
- Mixxx und VirtualDJ können im lokalen Studio den laufenden Titel pausieren. Nach der Live-Sendung geht die Musik weiter. [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71) [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72)
- Unter «Live-Eingänge» findest du die Verbindungsdaten für dein DJ-Profil und kannst sie einzeln kopieren. [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128)
- Nach einer frei wählbaren Anzahl von Liedern kann eine Senderkennung erklingen. Du kannst ihre Lautstärke anpassen. [#46](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/46)
- Für Nachrichten kannst du eine Uhrzeit und eine Priorität wählen. Der Sender protokolliert verpasste Termine. [#47](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/47)

## [0.7.0] – 2026-12-26

### In Kürze

Im Dashboard siehst du, wie viele Menschen gerade zuhören und wie viel Datenvolumen noch übrig ist. Wenn der Ton fehlt, findest du Hilfe direkt im Player. Du kannst die Hilfe öffnen, während das Radio weiterspielt.

### Sender und Player

- Die Dauertests für NAS und VPS melden fehlende Hörerlast, Lücken im Playerstatus und Prozessabbrüche wegen Speichermangels. [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196) · [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180)
- Der Browser-Test prüft die laufende Wiedergabe während der Hilfesuche auf 360 Pixel Breite. [#186](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/186)
- Der Player und die Einbettung erklären, was bei fehlendem Ton zu tun ist. Interne Anleitungen bleiben im Dashboard. [#186](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/186)
- Die lokale Vorschau und die öffentliche Infoseite kennzeichnen fehlende Datenschutzangaben. [#187](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/187)
- Der Player und die Einbettung verlinken Betreiber, Nutzungsbedingungen und Rechtehinweise. [#188](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/188)
- Das Dashboard zeigt bei leerem Hauptanschluss den laufenden Ersatzstream und dessen Titel. [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67)
- Nach einem fehlgeschlagenen Dauertest kann das Reparaturskript eine neue Messung starten. Die alte Datei bleibt erhalten. [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67)
- Stationsname, Logo und Akzentfarben lassen sich im Player unabhängig von der Softwaremarke hinterlegen. [#200](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/200)

### Hinzugefügt

- Die Installation und das Update sind im Projekt und in der lokalen Hilfe beschrieben. [#185](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/185)
- Die durchsuchbare Hilfe öffnet sich über der aktuellen Ansicht. [#186](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/186)
- Fehler und Ideen lassen sich offline vorbereiten, bearbeiten und kopieren. [#190](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/190)

### Behoben

- Der Testsender zählt vorgesehene Standardblenden bei unsicherem Beat oder unpassendem Tempo nicht mehr als technische Fehler. [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198)
- Beim Übernehmen der lokalen Vorschau bleibt die Messquelle erhalten. Falls sie fehlt, musst du sie neu wählen. [#95](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/95)
- Bei fehlenden Systemdaten führt ein Link zur Dienstverwaltung. Ein aktiver Testsender oder eine lokal registrierte adaptive Engine sperrt den Dashboard-Neustart. [#98](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/98)
- Die Dienstverwaltung zeigt die Wiederverbindung und verhindert weitere Aufträge während eines Neustarts. [#99](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/99)
- Das Monitoring unterscheidet physische Kerne von logischen Prozessoren und zeigt bei unvollständigen Daten keine geschätzte Kernzahl. [#96](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/96)
- Der Standalone-Sender verlängert nach wiederholten Fehlern die Wartezeit und berücksichtigt geplante Titelgrenzen. [#49](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/49)
- Ein isoliertes Testmodell prüft die Entscheidung über Haupt- und Ersatzquelle bei Netztrennung und Rückkehr. [#199](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/199)
- Die Laufwerksanzeige nutzt den tatsächlich verfügbaren Speicher. Die Werte für einzelne Container sind klar gekennzeichnet. [#87](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/87)

### Monitoring

- Das Monitoring zeigt aktive Streams, Hörer und Datenraten im Verlauf. [#86](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/86)
- Eine Karte fasst bekannte Orte von Verbindungen zusammen. [#88](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/88)
- Die Monatsansicht zeigt verbrauchtes und verbleibendes Datenvolumen sowie Messlücken. [#94](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/94)
- Unter Windows überwacht ein eigener Dienst Dashboard und Player und respektiert manuelle Stopps. [#100](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/100)
- Ein Test trennt die Netzwerkverbindung zum Controller und prüft den Titelwechsel sowie die spätere Übermittlung. [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197)
- Zwei Testhörer prüfen den Wechsel zum Ersatzsender und zurück. Der Test misst Stille und Empfangslücken separat. [#199](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/199)
- Eine optionale Prüfung unterscheidet kurze Pausen, Stille und Verbindungsabbrüche. [#48](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/48)
- Die Titelhistorie trennt beobachtete Wechsel vom Sendeplan und vermeidet doppelte Einträge bei einem Neustart des Dashboards. [#50](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/50)
- Der Mixvergleich misst auf Wunsch CPU, Arbeitsspeicher und den Beginn jeder Blende. [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198)
- Drei Hörproben vergleichen die einfache Blende mit dem Live-Mix. [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198)
- Die Statistik zeigt die Verbindungen zum lokalen Player und die internen Prüfverbindungen getrennt an. [#51](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/51)

## [0.6.0] – 2026-12-25

### In Kürze

Im Portal meldest du dich mit deiner E-Mail-Adresse und deinem Passwort an. Deine Sets und Pläne gehören zu deinem Konto. Admins brauchen zusätzlich einen persönlichen Code. Zum Radiohören brauchst du kein Konto.

Du kannst eigene Lieder als MP3 oder ZIP importieren. Gleiche Dateien werden übersprungen. Du kannst Listen aus TagStudioSX und DJ.Studio öffnen. Das Studio zeigt dir fehlende Titel und abweichende Laufzeiten. Im Wochenplan kannst du dein Set vorhören. Nach dem Set spielt der Auto-DJ weiter, wenn du den Sendeblock an den Controller übergeben hast.

### Hinzugefügt

- Das Portal trennt persönliche Pläne und Einstellungen, protokolliert Adminaktionen und bietet im Docker-Betrieb separate HTTPS-Zugänge für Studio und Player. [#217](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/217)
- Die Bibliothek übernimmt eigene MP3- und ZIP-Dateien mit eingebetteten Bildern und meldet Dubletten. [#70](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/70)
- Der Set-Editor übernimmt Namen und Reihenfolge aus TagStudioSX und meldet fehlende oder mehrdeutige Titel. [#35](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/35)
- Beim Set-Import siehst du, welche Titel Mixmarken mitbringen und wann Standardwerte gelten. [#36](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/36)
- Du kannst M3U- und M3U8-Listen mit oder ohne Mixmarken laden. [#37](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/37)
- Beim Import aus DJ.Studio siehst du abweichende Titellängen und die Setdauer. Im Wochenplan kannst du das Set vorhören. [#69](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/69)
- Aus mehreren Titeln der Bibliothek kannst du ein DJ-Set erstellen und als M3U8 speichern. [#156](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/156)
- Du kannst Sets kopieren und die Startzeiten der Titel prüfen. [#158](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/158)
- Im lokalen Radio- und Smart-Betrieb kannst du die Reihenfolge ab dem fünften Titel bestätigen. Der Sender berechnet Puffer und Übergänge neu. [#43](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/43)
- Eine Zeitleiste zeigt die geplanten Sendungen. [#44](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/44)
- Der Wochenplan prüft wiederkehrende Termine auf Überschneidungen und berücksichtigt die Zeitumstellung in Zürich. [#45](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/45)
- Der Wochenplan prüft die verfügbare Zeit und exportiert Sendeblöcke mit Mixmarken. Nach der Übergabe an den Controller spielt am Setende der Auto-DJ weiter. [#39](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/39)

### Behoben

- DJ-Sets erkennen fehlende Titel nach ihrer Rückkehr anhand der ursprünglichen ID. Die Mixmarken bleiben erhalten. [#38](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/38)
- Nach dem Neuladen bleiben die Auswahl und der letzte Schritt für Rückgängig erhalten. [#82](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/82)
- Übergangsvorgaben übernehmen nur geprüfte Effekte und die Blendendauer. Die Mixpunkte des Ziels bleiben erhalten. [#83](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/83)
- Die Set-Vorschau verwirft nach einem Stopp verspätet geladene Audiodaten. [#84](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/84)

## [0.5.0] – 2026-12-25

### In Kürze

Im Studio kannst du Übergänge vergleichen. Du siehst, wann das zweite Lied einsetzt und ob die Schläge zusammenpassen. Du kannst den ersten Schlag im Takt für jedes Lied bestätigen. Steht diese Angabe in der MP3, bleibt sie auch beim Umbenennen erhalten. Klicke links unten auf die Versionsnummer, um alle Änderungen zu lesen.

### Hinzugefügt

- Studio und Prüfplan lesen die bestätigte Takt-Eins aus dem erweiterten ID3-Raster. Der Import unterscheidet +0 von einer fehlenden Angabe ([#109](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/109), [#110](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/110)).
- Die Versionsseite zeigt die installierte und frühere Versionen auch ohne Internet ([#215](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/215)).
- Im Mix Inspector lässt sich die Takt-Eins pro Datei bestätigen. Der separate Prüfplan liest den lokalen Export mit `--confirmed` ([#109](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/109)).
- Der Messverlauf unterstützt Pfeiltasten, Pos1 und Ende. Ein verspäteter Abruf kann keine neuere Messreihe überschreiben ([#143](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/143), [#144](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/144), [#147](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/147)).
- Die Auswertung zeigt Unterbrechungsgründe und prüft die Profile für NAS und VPS ([#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67), [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196), [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180)).

### Geändert

- GitHub kann die Projekteinstellungen nach der korrigierten Repository-Freigabe wieder abgleichen ([#170](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/170)).
- Dashboard, Player und Projektseite verwenden die MusiCXtream-Wortmarke und eine lokal geladene Schrift ([#192](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/192), [#193](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/193)).
- Bei überlappendem Gesang muss die Alternative nachweislich frei von gemeinsamem Gesang sein. Die Vorschau unterscheidet lokale Varianten von Messungen ([#29](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/29), [#122](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/122), [#124](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/124), [#160](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/160)).

### Doku

- Projektseite, Vorschau und Versionshinweise in Einfacher Sprache für 0.1.0 bis 0.4.0 überarbeitet ([#212](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/212)).

## [0.4.0] – 2026-12-25

### In Kürze

Du kannst den Import nach einer Pause fortsetzen. Fertige Dateien bleiben gespeichert. Mit «Audio prüfen» kannst du ein Lied erneut prüfen. Du entscheidest für jedes Lied, ob die Hörer den Text sehen dürfen.

### Hinzugefügt

- **MP3-Import und Audioanalyse** ([#149](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/149), [#151](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/151)). Der Import liest die Angaben in der Datei. Fehlende Angaben zu Tempo und Takt kann der lokale Rechner ergänzen. Gespeicherte Markierungen bleiben erhalten.
- **Übertragung in Blöcken** ([#181](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/181), [#182](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/182)). Die Zentrale bestätigt den gespeicherten Stand. Nach einem Abbruch setzt der Import beim bestätigten Block fort. Prüfsummen schützen vor beschädigten Daten.
- **Songtexte** ([#33](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/33)). Im Studio sind vorhandene Texte sichtbar. Im Hörerplayer erscheinen nur freigegebene Texte zur aktuellen Datei.

### Geändert

- **Auto-DJ** ([#16](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/16), [#75](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/75), [#102](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/102)). Der Sender gleicht die Lautstärke nach der Blende an. Die Mixvorschau berücksichtigt früh ausklingende Titel und führt das Tempo des zweiten Titels zurück.
- **Windows-Start** ([#85](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/85), [#90](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/90)). Der Start prüft laufende Dienste und kann sie in getrennten Terminal-Tabs öffnen.

### Behoben

- **Bibliothek** ([#149](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/149), [#151](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/151)). Ein beschädigter Analyseeintrag blendet die übrigen Titel nicht mehr aus. «Audio prüfen» berechnet den betroffenen Eintrag neu.

### Sicherheit

- PR [#2](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/2) aktualisiert die CodeQL-Aktionen für Initialisierung und Analyse von 4.39.5 auf 4.39.7.

### Tests

- Der automatische Linux-Test prüft die Wiedergabe bei Ausfall und Neustart. Der 48-Stunden-Lauf hatte einen Quellenwechsel. Die Wiederholung ([#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67)) und die Tests auf NAS-Hardware ([#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196), [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197), [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198)) stehen aus.

### Doku

- [Prüfablauf für Import, Sender und Mixvergleich](docs/pruefung/ABNAHME-040.md) ([#149](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/149), [#151](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/151), [#182](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/182)).

## [0.3.1] – 2026-12-24

### In Kürze

Du siehst, wie lange die Musik noch reicht. Fällt die Planung aus, kann der Sender eigene Ersatzmusik spielen. Unter «Hilfe & Info» findest du die Version und die Änderungen.

### Hinzugefügt

- **Programmplanung** ([#175](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/175)). MusiCX Core, Beispielplan und Schnittstellen gehören jetzt zum Streaming-Projekt. Der Sender kann einen vollständigen Plan lokal abspielen.
- **Sendemonitor** ([#194](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/194), [#195](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/195)). Er zeigt den Vorrat und den Wechsel auf Ersatzmusik an. Die Bedienung für Import und Freigabe bleibt auf dem lokalen Rechner.

### Geändert

- Der Sender zieht übersprungene Liedanfänge von der Restzeit ab. Beim Übergang berücksichtigt er die Lautstärke beider Tonspuren ([#179](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/179), [#195](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/195)).

### Behoben

- Nach einem Neustart stellt der Sender die letzte Meldung erneut zu. Beim Planwechsel verhindert er direkte Titelwiederholungen ([#179](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/179)).

### Tests

- Der Linux-Test prüft den Ersatzton über dieselbe Hörverbindung. Nach dem Neustart wartet er auf die Antwort der Webanwendung. Der Test auf den beiden NAS-Geräten steht noch aus ([#194](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/194), [#195](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/195)).

### Doku

- [Installation mit Docker Compose](docs/plan/STANDALONE.md), [API v1](docs/API.md) und [Prüfablauf für NAS und Linux](docs/pruefung/NAS-PILOT.md) ([#178](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/178), [#195](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/195)).

## [0.3.0] – 2026-12-23

### In Kürze

Du siehst, wie lange das Lied noch läuft. Im Studio kannst du zwei Lieder vorhören. So hörst du vor der Sendung, wie sie zusammenpassen.

### Hinzugefügt

- **Dashboard und Player** ([#30](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/30), [#31](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/31), [#34](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/34)). Restzeit, nächster Übergang und Pegel sind auch bei eingebettetem Player ablesbar.
- **Live-Studio** ([#40](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/40), [#78](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/78), [#125](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/125)). Zwei Wellenformen helfen beim Vergleich. Filter, Echo und Basswechsel lassen sich lokal vorhören.

### Geändert

- Die Anzeige nennt die aktive Hörquelle. Bei Bedarf übernimmt Liquidsoap die Wiedergabe ([#133](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/133), [#134](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/134), [#136](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/136), [#138](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/138)).

### Tests

- Die Messung des Testsenders lässt sich nach einem Unterbruch wieder aufnehmen ([#132](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/132), [#137](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/137), [#142](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/142)). Die technische Prüfung umfasst die Anzeige und die Vorschau. Für die Klangbeurteilung ist eine Hörprobe nötig.

## [0.2.0] – 2026-12-23

### In Kürze

Du kannst zwei Lieder vergleichen. Die Anzeige zeigt dir, ob die Schläge zusammenpassen. Du siehst auch, ob das zweite Lied zu früh oder zu spät beginnt.

### Hinzugefügt

- **Mix-Vorschau**. Messwerte für Taktanfang, Zeitversatz und Tempoänderung helfen bei der Wahl des Übergangs ([#27](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/27), [#102](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/102)).

### Geändert

- Die automatische Prüfung wertet den gesamten Pull Request aus. Bei reinen Änderungen an ausgewählten Anzeigen entfällt der längere Docker-Audiotest ([#171](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/171)).

### Tests

- Die Studio-Tests laufen automatisch. Änderungen an der Mixlogik und neue Versionen durchlaufen weiterhin den vollständigen Audiotest ([#171](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/171)).
- Die synthetische WAV-Blende erreichte in einzelnen Läufen 45 ms Versatz. Der Grenzwert blieb bei 40 ms ([#164](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/164)).

## [0.1.0] – 2026-12-23

### In Kürze

Du wählst Musik auf deinem Rechner aus. Der Auto-DJ plant die nächsten 48 Stunden. Er ergänzt den Plan laufend. Im Dashboard kannst du den Sender prüfen und Musik vorhören.

### Hinzugefügt

- **Lokaler Testsender** ([#7](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/7), [#11](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/11)). Der Sender gibt Musik als MP3-Stream aus. Das Dashboard zeigt die Verbindung und die Lautstärke beider Kanäle.
- **Musikbibliothek** ([#12](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/12)). Der Import liest Titel, Interpret, Cover und Tonart. Filter und Vorschau helfen bei der Auswahl.
- **Auto-DJ**. Die Planung hält 48 Stunden Programm bereit und ergänzt den Vorrat laufend ([#14](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/14)).

### Geändert

- DJ-Sets lassen sich mit eigenen Startzeiten kopieren ([#157](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/157), [#158](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/158)). Auto-DJ und Mix Inspector vergleichen spätere Einstiege ([#159](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/159), [#160](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/160), [#161](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/161), [#162](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/162)).

### Behoben

- Die Bibliothek unterscheidet Fehler beim Lesen des Covers von Problemen beim Abspielen der MP3-Datei ([#163](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/163), [#165](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/165), [#166](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/166)).
- Dashboard und Player verwenden feste Dateien für Neustartanforderungen ([#167](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/167)).

### Tests

- Der interne Teststream nutzt ein künstliches Tonsignal ([#7](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/7)). Die 48 Stunden bezeichnen den geplanten Vorrat. Der Nachweis für einen unterbrechungsfreien Dauerbetrieb ist separat zu führen ([#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67)).

### Doku

- Die erste Projektseite enthält den Bericht zu den Repository-Einstellungen ([#1](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/1)).

### Weitere Änderungen am Pilotstand

- Bibliotheksauswahl an DJ-Sets anhängen, Mixmarken und Effekte als MusiCX-M3U8 sichern und lokale Liedtexte beim Vorhören anzeigen ([#156](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/156), [#32](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/32)).
- Pegelunterschiede bei gleichwertigen Mixpunkten berücksichtigen, ohne das Sendesignal zu verstärken ([#155](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/155)).
- Core-Revisionen vor der Aktivierung lokal prüfen, Ersatzrotation mit synthetischen MP3s simulieren und markierte Gesangsüberschneidungen beim adaptiven Mix berücksichtigen ([#9](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/9), [#10](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/10), [#29](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/29)).
- Abschnittswechsel abseits der Eins bei der Phrasenschätzung getrennt behandeln und konkurrierende Muster verwerfen ([#153](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/153)).
- Sperren vor Fehlerantworten bei MP3-Import, ID3- und Audioanalyse freigeben ([#154](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/154)).
- Phrasen über 8, 16 und 32 Takte für den Auto-DJ schätzen und Pegelsprünge am dekodierten Stream im Messverlauf kennzeichnen ([#153](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/153), [#28](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/28)).
- Auto-DJ nutzt stabile Bibliotheksanalysen und schätzt die Takt-Eins aus Bassakzenten und Abschnittswechseln ([#152](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/152)).
- Audio beim MP3-Import und auf Wunsch in der Bibliothek lokal analysieren. Intro, Outro und Beatphase als Schätzungen anzeigen ([#151](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/151)).
- ID3-Qualität filtern, offene Titel in kleinen Gruppen prüfen und TagStudio-Korrekturlisten als CSV exportieren ([#150](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/150)).
- Lokale MP3-Uploads mit Qualitätsampel, TagStudio-Hinweisen und Duplikatprüfung in der Bibliothek ([#149](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/149)).
- Hörbewertungen mit Startversatz und Beatphase der Messung speichern und auffällige Fälle zum Nachhören markieren ([#148](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/148)).
- Beatphase bei Basswechseln an fünf Positionen vor dem EQ im Messverlauf prüfen ([#147](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/147)).
- Basspunkt und Tempoverlauf im Messprotokoll speichern und beim Vorhören im Inspector rekonstruieren ([#146](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/146)).
- Mix Inspector übernimmt die Blendenart aus dem Messverlauf und stellt sie auf Wunsch wieder her ([#145](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/145)).
- Im Studio Blendenarten nach absoluter Startabweichung vergleichen und gezielt filtern ([#144](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/144)).
- Messverlauf im Studio mit grafischem Startversatz, grösster Abweichung und Übergangsart ([#143](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/143)).
- Veralteten Windows-Dauertest separat wiederherstellen, ohne den Sender zu unterbrechen ([#142](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/142)).
- Beatmessung erkennt parallele Starts über verschiedene Windows-Profile im selben Messordner und zeigt das Warten auf den ersten Wert an ([#141](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/141)).
- Der Windows-Watchdog kann den verwalteten Dauertest nach einem Prozessabbruch fortsetzen. Bei einem Quellenwechsel oder einer zu langen Lücke beginnt eine neue Reihe ([#140](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/140)).
- Beatmessung am adaptiven Hauptstream berücksichtigt reale Mixpunkte und die Rückkehr zum Originaltempo ([#139](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/139)).
- Dauertest mit Quellenkennung, Fortschritt und Fehlwerten im Monitoring sowie Statusabfrage per CLI ([#137](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/137)).
- Optionaler Windows-Start für den adaptiven Hauptstream, Schutz gegen Doppelstart und begrenzte Wiederanlaufversuche ([#138](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/138)).
- Optionale Übernahme des Testsenders am Hauptmount mit separater Icecast-Probe und Liquidsoap als Ersatzquelle ([#136](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/136)).
- Die Spielzeit des Testsenders lässt sich mit zwei Audiostellen des empfangenen MP3-Streams prüfen ([#135](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/135)).
- Now Playing und Mix Inspector folgen dem ausgewählten Stream mit eigener Testsender-Zeitachse und Pufferabgleich ([#134](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/134)).
- Monitoring mit Übergangsqualität, Fehlerraten und CPU-Verlauf des Testsenders ([#132](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/132)). Bevorzugtes Vorhören des Testsenders pro Browser ([#133](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/133)).
- MP3-Zeitstempellücken beim Zuschnitt kompensieren und Basswechsel im Testsender und MP3-Test nach der Tempoanpassung prüfen ([#131](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/131)).
- Ladeanzeige am Miniplayer und an Vorhörbuttons während Verbindungsaufbau, Puffern und Mixvorbereitung ([#130](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/130)).
- Doppelte automatische Live-Wiedergabe in verschiedenen Dashboard-Browsern verhindern und manuelle Übernahme ermöglichen ([#129](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/129)).
- Lokaler paralleler Teststream mit A/B-Hörproben, Bewertungen, Beatmessung und Ressourcenanzeige im Live-Studio ([#127](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/127)).
- MP3-Hörprobe aus dem Sendepuffer mit Stereo-Basswechsel, Tempoanpassung und klassischer Ersatzblende unter Admin ([#126](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/126)).
- Auto-DJ im Studio mit adaptivem Basswechsel, klassischer Rückfalloption, Hörbewertungen und Admin-Einstellung vorhören ([#125](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/125)).
- Studio vergleicht lokale Sync-Varianten und bietet geeignete Mixpunkte zur Hörkontrolle an ([#124](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/124)).
- Automatisches Live-Vorhören auf Dashboard und Live Studio mit 50 % Startlautstärke und Hinweis bei blockierter Wiedergabe ([#123](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/123)).
- Bassphase je Deck visualisiert und alternative Mixpunkte in ganzen Takten für die lokale Sync-Hörprobe ergänzt ([#121](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/121), [#122](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/122)).
- Unterbrochene Beatmessungen im lokalen Studio fortsetzen ([#119](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/119)). Offline-Prüfung auf wiederholten Versatz um einen halben Beat pro Deck ([#120](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/120)).
- Messverlauf mit Fortschritt und Filter, lokale Rekonstruktion von Übergängen und driftkorrigierter Basswechsel in der Sync-Hörprobe ([#116](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/116), [#117](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/117), [#118](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/118)).
- Live-Messreihen mit geprüftem Quellstart fortsetzen und unklare Titelwechsel überspringen ([#115](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/115)).
- Mix Inspector schätzt den Versatz vor der Sync-Hörprobe an fünf Stellen und weist auf unklare Bereiche hin ([#114](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/114)).
- Dauertest unterscheidet fehlende Titelzuordnung und Streamstatus ([#112](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/112)). Offline-Prüfung misst Sync an fünf Stellen ([#113](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/113)).
- Mix Inspector hält ein Titelpaar auf Wunsch für wiederholte Hörvergleiche fest ([#111](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/111)).
- MP3-Vorabtest für eingebettete Daten ohne Dateinamen, Projekt oder Cache als Ersatzquelle ([#110](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/110)).
- Akzente im 4/4-Takt prüfen, Unsicherheit anzeigen und die Eins für beide Decks getrennt vorhören ([#108](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/108)).
- Sendepuffer separat auf ganze Takte neu berechnen und relative Halbtaktversätze ausweisen ([#107](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/107)).
- Offline-Audiovergleich für schnellere und langsamere Folgetitel mit dem Studio-Renderer und separater Bassphasenmessung ([#106](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/106)).
- 22.12.2026 · [#105](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/105) — Jeder neue Vorhörstart setzt den lokalen Regler auf 50 %. Laufende Wiedergabe bleibt regelbar, Set-Pause behält den gewählten Wert.
- 22.12.2026 · [#103](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/103)/[#104](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/104) — Mix Inspector bindet die Hörprobe an die lokale Audioausgabe und hält beide Decks beim Live-Wechsel bis zum Fensterrand. Live-Zeit bleibt geschätzt. 44 Studio-Tests erfolgreich.
- 22.12.2026 · [#101](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/101)/[#102](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/102) — Studio mit separater Sync-Hörprobe. Taktursprung, Deck-B-Korrektur, lokale Bassimpulse und tonhöhenschonende Tempoanpassung mit sanfter Rückkehr. Hörvergleich und Übertragung auf den Sender offen, Dauertest unverändert.
- 22.12.2026 · [#68](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/68) — Ab der nächsten Messreihe deckweise Ersatzmesspunkte und Ablehnungsgrund im JSONL. Zwei eindeutige Treffer pro Deck und maximal 5 ms Abweichung bleiben Pflicht. Laufende Messung unverändert.
- 22.12.2026 · [#99](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/99)/[#100](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/100) — Lokaler Admin-Neustart mit separatem Watchdog für verwaltete Dashboard- und Player-Prozesse. Aktivierung über Restart-Dashboard.cmd, danach lokalen Neustart und Ausfall prüfen. Kein Senderneustart.
- 22.12.2026 · [#98](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/98) — Systeminformationen im Monitoring. Für ältere Dienste Restart-Dashboard.cmd einmal ausführen. Sender und Messungen bleiben aktiv.
- 22.12.2026 · [#97](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/97) — Einheitliche Dropdowns im Dashboard. Auswahl per Tastatur, lange Genres und schmale Ansichten im Browser geprüft. Browser ohne anpassbare Auswahllisten verwenden beim Öffnen die Systemdarstellung.
- 22.12.2026 · [#94](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/94), [#95](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/95), [#96](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/96) — Monatsbudget mit Zählrichtung, Verkehrsvolumen je Zeitraum und gesamt, Systemtyp und Kerne. Dashboard-Dienst für serverseitige Speicherung neu starten. Vorschau und Balken lokal geprüft, Linux-VPS noch offen.
- 22.12.2026 · [#93](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/93) — Miniplayer verwendet ab dem Laden dieselbe zentrierte Grafik wie nach dem Stoppen. Im Browser bei Menüwechsel und auf schmalem Bildschirm geprüft.
- 22.12.2026 · [#92](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/92) — Getrennte Menüansichten mit fixierter Kopfzeile und gemeinsamem Miniplayer. Alle zehn Ansichten, stummes Vorhören und Dashboard-Rücksprung lokal geprüft. Kopfzeile bleibt bei 375 und 1280 Pixel Breite sichtbar.
- 22.12.2026 · [#91](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/91) — Wiederholter Start prüft den Smart-Stream, Dienste und Messprozesse. Vorhandene Dienste ohne eigenen Tab erhalten Statusanzeigen im selben Terminalfenster. 14 lokale Startertests bestanden.
- 22.12.2026 · [#90](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/90) — Windows-Starter mit fünf CMD-Tabs und automatischem Dashboard-Aufruf. CMD-Aufrufe isoliert geprüft. Sichtbare Tabs und Docker-Start im Benutzerkonto noch zu prüfen.
- 22.12.2026 · [#86](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/86), [#87](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/87), [#88](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/88), [#89](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/89) — Monitoring mit Stream- und Titelverlauf, Datenraten, Ressourcen und lokaler Herkunftskarte. Pegelzahlen optional. Live-Status und Pegelschalter im Browser geprüft. Dashboard und Player für die neuen Messdaten separat neu starten, Sender weiterlaufen lassen.
- 22.12.2026 · [#85](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/85) — Windows-Start und -Stopp per Doppelklick. Isolierter Prozesslauf mit simuliertem Sender geprüft, echter Docker-Start noch offen.
- DJ-Sets auf der Zeitachse bearbeiten, Übergangspresets anwenden und das ganze Set lokal vorhören ([#82](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/82), [#83](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/83), [#84](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/84)).
- DJ-Sets aus M3U und M3U8 importieren, lokal bearbeiten, vorhören und mit Mixmarken im Wochenplan eintragen ([#37](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/37), [#38](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/38), [#39](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/39)).
- Lokaler Wochenplan mit Musikprofilen, DJ-Sets, Konfliktprüfung und Schweizer Zeitumstellung ([#45](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/45)).
- Sendeplan mit zwei Decks, grafischen Überblendungen, Live-Position, Zoom und verschiebbaren Blöcken im lokalen Entwurf ([#44](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/44)).
- Warteschlange als lokaler Entwurf mit geschützten Plätzen, Bibliothekssuche, Rückgängig und Übergangsvorschau ([#43](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/43)).
- Timingampel, Blendenbegründung, Zuordnung neuer Messungen und auswertbare Hörbewertungen pro Mixvariante ([#79](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/79), [#80](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/80), [#81](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/81)).
- Mix Inspector mit Beat- und Cue-Anzeige, Hörbewertung, Messwerten, Basswechsel und unabhängiger Basssteuerung ([#77](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/77), [#78](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/78)).
- Mixpunkte und Blende im Live Studio lokal je Titelpaar anpassen, vorhören und zurücksetzen ([#42](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/42)).
- Live Studio mit unabhängigem MP3-Pegel, Mix Inspector, Zoom und lokaler Stereovorschau ([#34](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/34), [#40](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/40), [#41](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/41)).
- Zeitangaben im Hörerplayer und iFrame kompakt unter der Steuerung platziert ([#76](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/76)).
- MusiCX Smart startet die Blende spätestens am benannten Outro-Cue oder am plausiblen analysierten Outro. Das gilt auch für die viersekündige Standardblende ([#75](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/75)).
- Dashboard, Player und iFrame zeigen Trackzeiten und den nächsten Mixbeginn ([#30](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/30), [#31](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/31)). Automatische Messreihe für adaptive Übergänge ([#74](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/74)).
- Stream-Probe unterscheidet Fehler bei Icecast, lokalen Dateien und FFmpeg und unterstützt Windows mit DJOID und WindowsApps-Alias ([#73](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/73)).
- Lokale Messung eines adaptiven Wechsels mit `python stream_probe.py` vergleicht beide Quellaufnahmen mit dem MP3-Ausgang ([#68](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/68)).
- Vier MP3-Wechsel im isolierten Pilot-Test vergleichen den unveränderten Einstieg mit einer Cue-Verschiebung von 20 ms ([#68](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/68)).
- Pilot-Test misst mit markierten WAV- und MP3-Quellen den zeitlichen Versatz beider Decks im Icecast-Ausgang ([#68](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/68)).
- Offline-Vergleich kürzerer Blenden und alternativer Einstiege ohne Änderung des Sendeplans ([#68](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/68)).
- Auto-DJ erklärt Standardblenden. Lokale Prüfwerkzeuge für Beatphase, Quellpegel und 48 Stunden Programmreserve ergänzt ([#26](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/26), [#27](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/27), [#28](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/28), [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67)).
- Separater Live-Player mit aktuellem Cover, Visualisierung, Kopierfunktion und einbettbarer Kompaktansicht ([#24](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/24), [#25](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/25)).
- Smart-Modus mit Audioanalyse, optionalem TagStudioSX-Cache, dynamischen Übergängen und Vorschau ([#19](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/19), [#20](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/20), [#21](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/21), [#22](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/22), [#23](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/23)).
- Radio mit laufend ergänztem 48-Stunden-Puffer, Tagesprofilen, Pegelregelung, Beatgrid- und Cue-Anzeige sowie Profilwahl im Dashboard ([#14](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/14), [#15](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/15), [#16](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/16), [#17](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/17), [#18](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/18)).
- Auto-DJ mit harmonischer Vier-Stunden-Rotation, vier Sekunden Überblendung und drei Folgetiteln im Dashboard ([#13](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/13)).
- Lokale MP3-Bibliothek mit ID3-Import, Cover, Camelot-Normalisierung, Filtern und Audio-Vorschau ([#12](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/12)).
- Lokales Dashboard mit Verbindungsstatus, MP3-Vorhören und Stereopegeln ([#11](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/11)).
- Interner MP3-Teststream mit synthetischem Signal und automatischer Audioprüfung ([#7](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/7)).
- Projektseite für MusiCX Streaming mit GitHub Pages und automatischem Einstellungsbericht ([#1](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/1)).
