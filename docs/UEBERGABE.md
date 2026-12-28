# MusiCX Streaming · Übergabe vom 28.12.2026

28.12.2026 · **0.8.0 – Live-Einspeisung und Sendebetrieb** · Der isolierte HTTPS-Test bestätigt beide Ansagen und die Rückkehr auf derselben Verbindung. [PR #271](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/271) ergänzt die Hörprobe im Live Studio. Die öffentliche Ausstrahlung bleibt gesperrt.

Die praktische Abnahme folgt in [0.11.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/15). Offen sind Mixxx und VirtualDJ, die VPS-Hilfe, die zugelassene Fremdquelle, der geplante Wechsel und die persönliche Hörprobe mit Musikabsenkung ([#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71), [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72), [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128), [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251), [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261), [#264](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/264), [#265](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/265), [#270](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/270)). Die Tests wurden verschoben und bleiben offen. [0.9.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/12) behandelt KI-Moderation und Musikredaktion.

27.12.2026 · [#270](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/270) · Das Live Studio mischt beide Ansagen im Browser zum aktiven Player. Die lokale Installation liest Jingles, das Admin-Portal die konfigurierte Ablage. Ohne Serverneustart ist die lokale Ordnerwahl möglich. Keine Änderung der Sendung oder der Standardwerte.

27.12.2026 · [#267](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/267) · Der gemeinsame Abrufdienst für geplante und spontane Fremdstreams verlangt mindestens TLS 1.2. Zertifikatsprüfung und Hostnamenprüfung bleiben aktiv.

27.12.2026 · [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261) · Im isolierten Docker-Test startet die Studioleitung eine spontane Session über das HTTPS-Portal. Ein Hörer bleibt von der eigenen Musik bis zur Rückkehr verbunden. Die Messung nutzt Testtöne. Mixxx, VirtualDJ und die freigegebene externe Quelle sind separat zu prüfen.

27.12.2026 · [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261), [#264](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/264), [#265](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/265) · Automatisch geprüft sind die Auswahl beider Eingänge, die Verbindungsanleitung mit Testprofil, fehlende Ansagen, Stille sowie Rückkehr und volle Lautstärke nach Abbruch oder Zeitlimit. Die Hörprobe mit echten DJ-Programmen am HTTPS-Piloten bleibt offen.

27.12.2026 · [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251) · Der optionale Senderzusatz `compose.scheduled.yaml` prüft freigegebene Termine und holt den Ton über den getrennten Abrufdienst. Die lokale Abnahme am Hörerstream mit zugelassener Quelle bleibt offen. Keine öffentliche Freigabe.

27.12.2026 · [#265](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/265) · Spontane DJ-Session mit Vorhören, gespeichertem Jingle-Paar und 0 bis 30 dB Musikabsenkung. Die Live-Quelle pausiert die Rotation nur für ihren eigenen Ton. Der lokale Hörer-Test im HTTPS-Pilot steht aus. Die WAV-Dateien bleiben ausserhalb von Git.

27.12.2026 · [#264](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/264) · [Jingles und DJ-Kurzanleitung](../Jingles/README.md). Standardpaar und benannte Unterordner für spontane Sessions. Praxistest im HTTPS-Portal mit Mixxx und VirtualDJ offen.

27.12.2026 · **0.8.0** · [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261) · [Spontane DJ-Session](pruefung/DJ-SESSION-080.md) als separates Pilotmodul. Direkter DJ-Eingang und freigegebene HTTPS-MP3-Quelle mit zwei Pflichtansagen. Die gemeinsame Abnahme am Hörerstream mit echter Quelle, Mixxx und VirtualDJ ist offen.

27.12.2026 · **0.8.0** · [#260](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/260) · Das lokale Dashboard zeigt alle 13 Menüpunkte bei 1280 × 720 und 1366 × 768 ohne Scrollen. Bei 1024 × 600 scrollt die Liste. Bei 390 × 844 bleibt die Navigation horizontal. Schrift und Symbole bleiben gleich gross.

26.12.2026 · **0.8.0** · [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251) · Die optionale [Pilotfreigabe](pruefung/FREMDSTREAM-080.md) prüft die gespeicherte Revision und bereitet die Jingles vor. Admins können die Freigabe zurückziehen. Der dauerhafte Betrieb und der isolierte externe Abruf bleiben offen. Keine öffentliche Ausstrahlung.

26.12.2026 · **0.8.0** · Für [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251) prüft der Testsender einen separat übergebenen Plan mit echter Uhr und WAV-Dateien. Die Freigabe im Portal und der dauerhafte Betrieb sind noch offen. Für [#254](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/254) prüft der Player die Medienkennung direkt vor dem Setzen der Audio-URL.

26.12.2026 · **0.8.0** · [#253](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/253) ist integriert. Für [#254](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/254) verwenden beide Jingle-Player feste Beschriftungen. Den Abschluss des Funds prüft CodeQL auf dem Hauptzweig.

26.12.2026 · **0.8.0** · Die geführte Hörprobe und Planung sind mit [#250](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/250) und [#252](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/252) integriert. Für [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251) prüft eine eigene HTTPS-Quelle die zeitgesteuerte Umschaltung im Labor. Die Laborprüfung verarbeitet den gespeicherten Portaltermin, überprüft den Vorrang eines aktiven DJ-Eingangs und protokolliert das Ergebnis in SQLite. Die ausdrückliche Übergabe an den Sender, der laufende Planungsdienst und die reale Quellenanbindung bleiben offen. Die öffentliche Ausstrahlung bleibt gesperrt.

26.12.2026 · **0.8.0** · [#249](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/249) ist integriert. [#250](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/250) bereitet die Hörprobe vor. Für [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251) gibt es die [Planung mit zwei Pflicht-Jingles](pruefung/FREMDSTREAM-080.md) und eine simulierte Übergabe. Automatische Ausstrahlung und öffentliche Freigabe bleiben gesperrt.

26.12.2026 · **0.8.0** · [PR #246](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/246) ist integriert. Der [durchgehende Audiotest](pruefung/LIVE-080.md) ergänzt die getrennten Prüfungen von Eingang und Player. Offen bleiben Mixxx [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71), VirtualDJ [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72) und das VPS-Profil [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128).

Für [#247](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/247) und [#248](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/248) nutzt die DJ-Anmeldung nun scrypt und eine verdeckte Eingabe. Vorhandene DJ-Profile aus dem ersten Pilotstand müssen neu eingerichtet werden. Der [CodeQL-Lauf auf main](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/51934855275) nach [PR #249](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/249) hat beide Issues geschlossen.

Die [geführte Hörprobe](pruefung/LIVE-080.md#geführte-hörprobe) erkennt pro DJ-Programm eine eigene Folge von drei Prüftönen. Der Wechsel zwischen lokalem und abweichendem Hostnamen und Port wird im isolierten HTTPS-Portal geprüft. Auf diesem Windows-Arbeitsplatz sind Docker-Zugriff und lokale Socket-Verbindungen für die Testumgebung gesperrt.

**[0.11.0 – Abschliessende Infrastruktur- und Dauertests](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/15)** · Nach 0.10.0 stehen diese fünf Prüfungen an.

- [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67) Neuer 48-Stunden-Lauf ohne Quellenwechsel.
- [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180) VPS-Vergleich nach NAS-Auswertung.
- [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196) Synology-Geräte vergleichen und 72 Stunden messen.
- [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197) Ausfallsicherheit auf zwei physischen Geräten prüfen.
- [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) Hörvergleich und Messung auf Zielhardware.

26.12.2026 · **0.8.0** · [Kennungen und Einspielzeiten](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/245) sind integriert. [Live-Eingänge und persönliche Verbindungshilfe](pruefung/LIVE-080.md) sind optional. Die Abnahme mit [Mixxx](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71), [VirtualDJ](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72) und [entferntem Profil](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128) steht aus. Keine öffentliche Ausstrahlung. Die fünf Infrastrukturprüfungen bleiben offen.

26.12.2026 · **0.8.0 in Arbeit** · [Kennungen und feste Einspielzeiten](pruefung/EINSPIELUNGEN-080.md) für den Standalone-Import mit `--inserts` ([#46](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/46), [#47](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/47)). Lokaler Test mit FFmpeg und simuliertem Ausfall bestanden. Hörprobe im Pilotbetrieb ausstehend. [Live-Einspeisung und Betriebsprüfungen](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/10) bleiben offen. Öffentliche Ausstrahlung bleibt gesperrt.

26.12.2026 · **[Version 0.7.0](../CHANGELOG.md) · Monitoring, Administration und Ausfallschutz** · 20 Issues abgeschlossen. Die [Betriebsprüfung](pruefung/BETRIEB-070.md) umfasst den lokalen Pilotbetrieb und das isolierte Docker-Netz. Die Prüfung der Betreiberangaben [#187](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/187) gilt nur für den lokalen Betrieb. Die öffentliche Freigabe bleibt über [#62](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/62) gesperrt.

**[0.8.0 · Live-Einspeisung und Sendebetrieb](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/10)** · Jingles [#46](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/46), feste Einspielzeiten [#47](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/47), gemeinsame Live-Übernahme für Mixxx [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71) und VirtualDJ [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72) sowie installationsbezogene Hilfe [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128). Offen übernommen wurden der 48-Stunden-Test [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67), der NAS-Vergleich [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196), der Betrieb auf zwei Geräten [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197), der Hörvergleich auf Zielhardware [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) und bei Bedarf anschliessend der VPS-Vergleich [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180). Die bisherigen Messungen bleiben dokumentiert.

26.12.2026 · [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196) · [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180) · Beide Dauerprofile mit synthetischen Daten geprüft. Zehn Hörer sind das Mindestziel. Fehlende Linux-Zähler sind kein Beleg für fehlerfreien Betrieb. Zielmessungen stehen aus.

26.12.2026 · **0.7.0 · [#186](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/186)** · Automatischer Test der mobilen Hilfe mit laufendem Prüfton. Der Test vergleicht die Wiedergabezeit vor, während und nach der Suche sowie Titel und Ansicht.

25.12.2026 · **0.7.0 · [Betriebsprüfung](pruefung/BETRIEB-070.md)** · [#50](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/50), [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197), [#200](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/200) · Getrennte Datenordner für Sender und Controller, vier eindeutige Sendeereignisse nach Neustart und zwei wiederhergestellte Sendermarken geprüft. Die öffentliche Hilfe [#186](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/186) zeigt nur Hinweise für Hörer. Die Messungen auf den Zielgeräten fehlen noch.

26.12.2026 · [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) · [Mixvergleich](pruefung/MIXVERGLEICH-070.md) unter Windows mit 45 planmässigen Mixpunkten. NAS und Hörtest bleiben offen.

26.12.2026 · [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) · Drei A/B-Paare mit Prüftönen erzeugt. Der Effektivpegel der einfachen Blende lag 1,76 dB tiefer. Persönliche Hörbewertung und Zielhardware bleiben offen.

25.12.2026 · **0.7.0** · [#95](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/95), [#98](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/98), [#99](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/99) · Admin und Monitoring mit simuliertem Verbindungsabbruch und gesperrtem Neustart getestet. Im Windows-Pilot die Wiederverbindung in einer Sendepause prüfen.

26.12.2026 · [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67) · Leere Icecast-Einträge ohne Quelldaten verdecken den gestarteten Smart-Stream nicht mehr. Ein aktiver Sender behält Vorrang. Der 48-Stunden-Test steht aus.

26.12.2026 · [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67) · `Repair-Dauertest.cmd` kann nach einem abgeschlossenen Fehlversuch nur die Messung neu starten. Im Windows-Profil starten und die neue Datei sowie steigende Messpunktzahl mit `python live_check.py --status` prüfen. Der Lauf mit einem Quellenwechsel bleibt fehlgeschlagen.

25.12.2026 · **0.7.0 in Arbeit** · Systemübersicht [#96](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/96) und Speicherbelegung [#87](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/87). Im Monitoring CPU-Topologie, belegten und verfügbaren Speicher sowie die getrennten Containerwerte prüfen. Bei älteren Messungen bleibt die Verfügbarkeit unbekannt. Die fünf Praxistests sind weiterhin offen.

26.12.2026 · [#199](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/199) · [Ersatzsender](pruefung/ERSATZSENDER-070.md) im isolierten Docker-Netz geprüft. Beide Clients blieben verbunden. Die Standortprüfung ist separat durchzuführen.

26.12.2026 · [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197) · Der [Netzwerktest](pruefung/BETRIEB-070.md) trennt den laufenden Controller vom internen Docker-Netz. Zwei physische Geräte bleiben für die Abnahme erforderlich.

25.12.2026 · **Lokale Hilfe für 0.7.0** · [#185](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/185), [#186](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/186), [#190](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/190) · [Installationsanleitung](INSTALLATION.md), kontextbezogene Suche und Berichtsvorschau. Vor Abnahme auf frischem System und auf Mobilgerät prüfen. Es wird kein Bericht automatisch übermittelt.

26.12.2026 · [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) · Die Auswertung trennt geplante Standardblenden von technischen Fehlern. Im untersuchten Plan gab es fünf Fälle mit unsicherem Beat und drei ohne passende Länge. Alte Messreihen bleiben unverändert.

25.12.2026 · **[Version 0.6.0](../CHANGELOG.md)** · Alle 16 Issues zu Portal, DJ-Sets, Importen und Sendeplanung sind abgeschlossen. Die automatischen Prüfungen auf main waren erfolgreich. Die fünf Praxistests [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67), [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180), [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196), [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197), [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) bleiben im [Meilenstein 0.7.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/9) offen. Als Nächstes folgt die Systemübersicht [#96](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/96).

25.12.2026 · **Signal und Statistik für 0.7.0** · [#48](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/48), [#50](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/50), [#51](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/51) · Optionale Signalprüfung, Titelverlauf und getrennte Zähler für Player und interne Tests. Die Stichproben ersetzen kein lückenloses Sendeprotokoll. Am Piloten Ton und Unterbrechungen mit separatem Teststream prüfen. Keine automatische Umschaltung.

25.12.2026 · **Portal für 0.6.0** · [#217](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/217) · [Anmeldung, Konten, Betriebsprotokoll und Docker mit HTTPS](pruefung/PORTAL-060.md). Eigene Pläne und Einstellungen je Konto, gemeinsame Musiktitel und getrennter Player. Keine öffentliche Freigabe. Die bisherigen Pilotdienste bleiben lokal.

25.12.2026 · **0.6.0 – Dateiimport** · [#69](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/69) und [#70](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/70). [Beispielset und lokaler Suno-Import](SCHNITTSTELLEN.md#playlist-import). Für den Vergleich dienen Testdaten. Kein Zugriff auf ein Suno-Konto und keine Übertragung an den Sender.

25.12.2026 · **Sendeblock** · [#39](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/39). [Einmaliger Export zum Standalone-Controller](AUTO-DJ.md#einen-sendeblock-an-den-standalone-controller-übergeben). Der lokale Scheduler wechselt im Test nach 53 Sekunden zur Rotation. Keine automatische Serienübernahme. Kein Test am produktiven Sender.

25.12.2026 · **0.6.0 – Warteschlange** · [#43](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/43). [Übernahme in Radio und Smart](AUTO-DJ.md#reihenfolge-für-den-sender-übernehmen) mit Abgleich der Sendesitzung und der ersten vier Titel. Temporärer Testpuffer mit echten Planungsfunktionen, simuliertem Live-Status und Testdateien. Kein Eingriff in den laufenden Sender.

25.12.2026 · **0.6.0 – Playlist-Import** · [#35](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/35), [#36](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/36), [#69](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/69) und [#70](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/70). [Austauschformat und Testgrenzen](SCHNITTSTELLEN.md#playlist-import). Die Vorschau spielt eine Kopie des gespeicherten Sets. 105 Studio-Tests mit Beispieldaten. Für DJ.Studio fehlen die Gegenprobe mit einer Originaldatei und der Hörtest. Für Suno ist kein Abruf bestehender Audiodateien per API bestätigt. Der Sender bleibt unverändert.

25.12.2026 · **Player für 0.7.0** · [#187](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/187), [#188](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/188), [#200](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/200) · [Senderangaben](SENDERANGABEN.md) als lokale Konfiguration und öffentliche Vorschau. Betreiberprüfung, Mobilabnahme und Abstimmung mit den Stream-Metadaten stehen aus.

25.12.2026 · **DJ-Sets für 0.6.0** · [Prüfanleitung](pruefung/DJ-SETS-060.md) zu [#38](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/38), [#39](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/39), [#82](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/82), [#83](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/83), [#84](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/84). Speichern, Rückgängig, Vorgaben und Abbruch sind mit Testdaten geprüft. Bedienung und Hörprobe im Browser stehen aus.

25.12.2026 · **MP3-Import und Planung** · [#109](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/109) und [#110](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/110) lesen eine bestätigte Takt-Eins im [erweiterten ID3-Raster](pruefung/ABNAHME-050.md#takt-eins-in-der-mp3). Der TagStudioSX-Schreiber ist separat zu ergänzen. Für 0.6.0 sind Login und Rollen ([#217](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/217)) sowie die Tests [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67), [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180), [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196), [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197), [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) eingeplant.

25.12.2026 · **Wiederverbindung für 0.7.0** · [#49](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/49) und [#199](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/199) · [Prüffolge](pruefung/ERSATZSENDER-070.md). Wartezeiten und Quellenauswahl simuliert. Der Umschaltversuch im isolierten Netz bleibt offen.

25.12.2026 · **Version 0.5.0** · [Mixqualität und Hörvergleich](pruefung/ABNAHME-050.md). Das Studio zeigt den Startversatz, vergleicht Übergangsarten und übernimmt bestätigte Taktpositionen. Die Versionshinweise sind lokal im Dashboard verfügbar. [0.6.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/8) beginnt mit dem persönlichen Portalzugang und getrennten Rechten für Benutzer und Admins ([#217](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/217)). Öffentlicher Player und interner Sender bleiben getrennt.

25.12.2026 · **Version 0.4.0** · Der Import setzt unterbrochene Übertragungen fort. Die lokale Analyse lässt sich pro Titel wiederholen. Das Studio zeigt Songtexte an. Im Player ist dafür eine Freigabe pro Titel nötig. [Prüfstand](pruefung/ABNAHME-040.md) und [Versionshinweise](../CHANGELOG.md#040--2026-12-25).

**Stand nach der Prüfung** · Der Streaming-Import liest die optionale Bestätigung aus der MP3 ([#109](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/109), [#110](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/110)). Für den Export muss TagStudioSX die Erweiterung noch schreiben. Der Einstellungsabgleich ([#170](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/170)) läuft wieder. Die Wiederholung des 48-Stunden-Tests, der VPS- und NAS-Vergleich, der autonome Sender und der Vergleich der Mixverfahren sind zusammen mit dem Portalzugang für [0.6.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/8) eingeplant. Die geschlossenen Beta-Issues wurden beim Abschluss nicht erneut praktisch getestet.

24.12.2026 · **Entwicklung 0.4.0** · Teil von #149 und #151. Defekte Einträge im lokalen Prüf- und Analysespeicher werden einzeln übersprungen. Ein nicht lesbarer SQLite-Speicher verhindert die Anzeige der importierten Titel nicht mehr. Einzelne ungültige Analysen lassen sich über «Audio prüfen» erneut berechnen. Die Anwendung überschreibt keine defekte Datenbank. Import, Wiederanlauf und Hörprobe mit eigenen Dateien bleiben zur Abnahme offen.

24.12.2026 · **Version 0.3.1** · Softwareumfang freigegeben, alle Issues des Meilensteins geschlossen. [Linux-Test](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/51415548560) mit Senderausfall und Wiederanlauf bestanden. Die Grenzen der Abnahme sind im [Prüfplan](pruefung/NAS-PILOT.md) dokumentiert. Für 0.4.0 zuerst MP3-Import und lokale Analyse (#110, #149, #151) abgleichen. NAS-Vergleich und VPS-Bedarf folgen separat (#196, #180).

**Entscheid vom 24.12.2026** · 0.3.1 umfasst die Softwareabnahme. Im Standalone-Betrieb genügt der lesende Sendemonitor mit Player-Link. Import und Planfreigabe bleiben lokal. Die Projektleitung hat #194 und #195 zum Abschluss freigegeben. Für den vollständigen Offline-Test, den Windows-Rückweg und die Hörprobe mit eigenen Titeln liegen keine separaten Testprotokolle vor. Der NAS-Vergleich (#196) und die bedarfsabhängige VPS-Prüfung (#180) gehören zu 0.4.0. Für den 72-Stunden-Test gelten mindestens zehn gleichzeitige Hörer, mit 48 Stunden ohne Core und Arbeitsrechner.

23.12.2026 · #195 · Beim Senderstopp fehlte die Reserveanzeige im [Linux-Test](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/51413893708). Der Sender hält jetzt eine Dateisperre während seiner Verbindung. Der Hörertest prüft den 330-Hz-Ton am selben Anschluss. Lokale Messung mit vier Testtiteln ergab 148 Sekunden Audio bei 192,05 kbit/s, drei Überblendungen mit 106–115 ms Rechenzeit und keine erkannte Stille ab zwei Sekunden. Das ist keine NAS-Messung.

23.12.2026 · 0.3.1 · #180, #194–#196 · [NAS-Test und vorläufige Entscheide](pruefung/NAS-PILOT.md). Der [Linux-Lauf](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/51381896201) bestätigte Wiederanlauf und Core-Ausfall nach der Bereitschaftskorrektur. Der neue Stand korrigiert Pufferzeiten mit Einstiegspunkten, ergänzt einen lesenden Sendemonitor, pegelangepasste Übergänge und Einzelmessungen pro Hörer. Lokale Testmusik ergab 4704 Einträge über rund 49 Stunden. Hardwaremessungen, Windows-Rückweg und Hörabnahme bleiben offen.

23.12.2026 · #177, #179, #195 · Linux-Pilot mit 6295 Einträgen über 49,01 Stunden geplant. Der Testhörer empfing während des 37-sekündigen Ausfalls von Core und WebApp beide Titel und dekodierbares Audio. Der erste Lauf scheiterte danach beim sofortigen Statusabruf. Der Wiederanlauftest wartet jetzt auf die WebApp.

23.12.2026 · #179 · Nach einem Neustart stellt der Sender die letzte Meldung erneut zu. Beim Planwechsel überspringt er direkte Wiederholungen.

23.12.2026 · Entwicklung 0.3.1 · [Standalone-Pilot](plan/STANDALONE.md) und [API v1](API.md) für #177–#179, #194 und #195. #183, #184, #189 und #191 ergänzen Hilfe & Info. Lokaler Audiotest mit synthetischen Titeln, Core-Ausfall, Ersatz und neuer Revision bestanden. Die WebApp im Compose-Piloten dient der Überwachung. Windows-Studio bleibt separat. Offene Nachweise umfassen Linux-Integration, Windows-Rückweg, echte Ausfallmessung sowie Last und Dauerbetrieb auf NAS und gegebenenfalls VPS (#180, #196). Keine Hardwarefreigabe.

23.12.2026 · [Self-Hosting und NAS](KONZEPT-SELF-HOSTING.md) · #177, #180 und #182 präzisiert. 0.3.1 prüft Unabhängigkeit, Compose und NAS einzeln (#194–#196). 0.4.0 vergleicht zwei Hosts und Mischverfahren (#197–#198). 0.7.0 plant Standby und Senderbranding (#199–#200). 0.10.0 umfasst Auslieferung, Einrichtung, Rollback, Relay, Lastgrenzen und Betriebsanbindung (#201–#206). Offen sind Messungen, Rollenzuteilung, Upload, USV und VPS-Entscheid. Keine Beschaffung oder Installation.

23.12.2026 · #193 · Links oben steht die Wortmarke MusiCXtream, darunter «developed by MarKusSX». MusiCXtream erscheint im Dashboard, im Player und auf beiden Projektseiten. Space Grotesk liegt mit OFL-Lizenz unter `site/`. Bestehende Dashboard- und Player-Prozesse liefern die neue Schrift erst nach ihrem nächsten Start aus. Den laufenden Dauertest dafür nicht unterbrechen. Stream-Namen, URLs und Exportformate bleiben stabil.

23.12.2026 · #192 · [MusiCXtream](BRANDING.md) ist als Produktname festgelegt. Dunkle Wortmarke freigegeben, helle Variante als Entwurf dokumentiert. Website und Medienablage verweisen auf das Konzept. Keine Änderungen an Anwendung, URLs oder technischen Namen.

23.12.2026 · #175 · Core und Streaming werden gemeinsam gepflegt. [Programmplanung](CORE.md), [Schnittstelle](SCHNITTSTELLEN.md) und [Git-Archiv](archiv/core/README.md) liegen hier. Die [Core-Seite](https://markuskeller8200.github.io/markussxch-musicx-streaming/core/) und die [Streaming-Seite](https://markuskeller8200.github.io/markussxch-musicx-streaming/) verwenden denselben Pages-Workflow. Nur das Verzeichnis `site/` wird als Website veröffentlicht. Alte externe Links auf die frühere Core-Adresse müssen angepasst werden. Der Dauertest läuft unverändert weiter.

23.12.2026 · 0.3.0 · Dashboard, Player und Live-Studio. 13 Issues technisch abgenommen. [Prüfprotokoll](plan/VERSIONEN.md). Für [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) bleiben der Lautstärkeausgleich (#16), der Dauertest (#67), die Hörvergleiche und Mixkorrekturen (#68, #75, #102, #127), der Windows-Start und -Stopp (#85, #90), die schwankende WAV-Messung (#164) und die Actions-Anmeldung (#170) offen. Auch der Abhängigkeits-PR #2 ist dort eingeplant. Den laufenden Sender bis zur Auswertung von #67 nicht neu starten. Die lokale Messreihe hatte bei der Prüfung 809 Werte ohne Lücke.

23.12.2026 · 0.2.0 dokumentiert den geprüften Umfang der adaptiven Übergänge aus dem Pilotstand und beschleunigt die CI für reine Anzeigeänderungen. Die 17 noch offenen Aufgaben wurden in [0.3.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/11) weitergeplant. Dazu gehören der laufende 48-Stunden-Test (#67), die Windows-Abnahme (#85, #90), der Hörvergleich und die schwankende Messung der synthetischen WAV-Blende (#164). Die Freigabe bestätigt keine abgeschlossene Langzeitprüfung. Den Sender während der Messung weiterlaufen lassen.

23.12.2026 · #171 · Die Pflichtprüfung bleibt auf Ubuntu. Bei Änderungen am Dashboard-Layout, an CSS, monitor.js oder library.js reichen Python- und Studio-Tests. Die Datei dashboard/ui.js enthält auch Mixlogik und löst weiterhin den Audiotest aus. Für Release-Branches, manuelle Läufe, unbekannte Dateilisten und sonstige Codeänderungen läuft die vollständige Prüfung. Die Dokumentationsprüfung bleibt beim Blueprint.

23.12.2026 · Release 0.1.0 für den lokalen Pilotbetrieb. #67, #85 und #90 sind dem [Meilenstein 0.2.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/5) zugeordnet. Den laufenden Dauertest nicht durch einen Neustart unterbrechen. Erst danach Start und Stopp im Windows-Benutzerkonto prüfen. Der Starter verwendet für Dashboard und Player feste Anforderungsdateien (#167). Hinweise im Dashboard unter Admin → Was ist neu in MusiCX 0.1.0?

23.12.2026 · 0.1.0 · Dashboard, Programmreserve und Profilsteuerung geprüft. Nachweise zu #11, #14 und #18 im [Prüfprotokoll](plan/VERSIONEN.md). Für #67 die vollständige 48-Stunden-Messung abwarten. Anschliessend #85 und #90 gemeinsam im Windows-Benutzerkonto prüfen. Bis dahin den Sender unverändert weiterlaufen lassen.

23.12.2026 · [Versionsplanung](plan/VERSIONEN.md) · Für die Abnahme gelten die GitHub-Meilensteine 0.1.0 bis 0.10.0 und der Blueprint-Ablauf Planen, Freigeben, Testen, Fertig. Die Zuordnung ändert keine Freigaben. 0.1.0 bleibt bis zur Abnahme einschliesslich des vollständigen Dauertests offen.

23.12.2026 · #166 · Optional `python -B tagstudio_export.py --locate ZIELORDNER` verwenden. FFmpeg liest nur Titel mit Header- oder Decoderwarnung einzeln bis zum ersten Fehler. Position geschätzt aus ausgegebenen PCM-Samples, Restzeit bezogen auf die vollständig dekodierte Länge. Leere Werte bedeuten unbekannt. 25/25 lokal eingegrenzt, davon 7 am Ende (<0,1 s), 12 mit 6,9 bis 25,7 s Rest und 6 mit rund 210 bis 216 s Rest. Keine Aussage über Hörbarkeit oder Beatversatz. Für die Hörprobe vor dem angegebenen Zeitpunkt starten. 181 Python-Tests bestanden.

23.12.2026 · #165 · Lokaler TagStudio-Export mit `python -B tagstudio_export.py ZIELORDNER` in ein vorhandenes privates Verzeichnis ausserhalb des Repos. Jeder Lauf erstellt einen neuen Unterordner mit MusiCX-Audio.m3u8, MusiCX-Cover.m3u8 und MusiCX-Befunde.csv. Die Listen enthalten absolute Pfade, nur lokal in TagStudio öffnen. Der Export nutzt den Analyse-Cache und prüft bei Treffern Grösse und Zeitstempel. Bei übersprungenen Dateien Katalog und Analyse aktualisieren. 25 Audioeinträge und ein separater Covereintrag geprüft. TagStudio #493 und #494 für die Nachprüfung. Keine automatischen Reparaturen. 179 Python- und 92 JS-Tests bestanden.

23.12.2026 · #163 · Katalogprüfung abgeschlossen und über das separate Dashboard verifiziert. 1’610 geprüft, 1’585 ohne Audiobefund, 23 mit Headerfehlern, zwei mit anderen Decoderfehlern. Kein vollständig unlesbarer Titel. Ein PNG-Fehler betrifft das Cover und wird getrennt angezeigt. Keine MP3s verändert. 177 Python- und 92 JS-Tests bestanden. Beim nächsten regulären Dashboard-Start unter Bibliothek → Audio auffällig prüfen.

23.12.2026 · #163 · Bibliothek prüft beim MP3-Import und über «Audio prüfen» im selben FFmpeg-Durchgang auch Decoderfehler, fehlende Frame-Header, Stille und Laufzeitabweichungen über 3 s. «Audio auffällig» filtert Warnungen und nicht decodierbare Titel unabhängig von ID3. Alte Beat-Analysen ohne Audioprüfung können nachgeholt werden. Grenze 30 Minuten pro Datei, Beat-Analyse ab 30 Sekunden. Ergebnisse in der lokalen Qualitätsdatenbank nach Datei-ID, Grösse und Zeitstempel. Keine Sperre, Änderung oder Löschung der Originale. Vier bekannte Headerfehler und fünf unauffällige Vergleichsdateien korrekt erkannt. 176 Python- und 92 JS-Tests bestanden. Der Katalogdurchlauf wurde separat gestartet. Nach regulärem Dashboard-Neustart die Filter prüfen. Der alte Dienst liefert noch keine Qualitätsdaten.

23.12.2026 · #162 · Smart-Mix verwendet dieselbe FFmpeg-Auswahl wie die Stream-Messung. Der lokale WindowsApps-Alias ergab WinError 1920, der vorhandene Ersatzdecoder las dieselben Dateien. Im Offline-Abbild der Rotation mit 553 Titeln konnten alle 205 fehlenden Analysen im Arbeitsspeicher ergänzt werden. Von 552 Übergängen hatten danach 464 einen Beatplan und 88 keinen zuverlässigen Beatplan. Die Analyse wurde nicht in den laufenden Puffer geschrieben. Beim nächsten regulären Start der Smart-Planung Cache und Übergänge neu prüfen. 173 Python- und 92 JS-Tests bestanden.

23.12.2026 · #161 · Korrektur zu #160. Die Einstiegsmarke von Nr. 10 heisst in der MP3 «Energy 6». Die alte Zeitliste enthielt keine Beschriftungen. Serato-Marken «Energy 1» bis «Energy 10» sind jetzt Empfehlungen. Bei gleicher Position gewinnt eine verbindliche Marke. Unbeschriftete, unbekannte und alte Cues bleiben geschützt. Die bisherigen Zeitfenster und die Outro-Grenze gelten weiterhin. Der Inspector zeigt den Unterschied. Bei der nächsten regulären Aktualisierung des Pools liest MusiCX alte Zeitlisten neu ein. Bereits veröffentlichte Pläne bleiben bis zur Neuplanung unverändert.

Offline mit zehn Titelpaaren aus der Messreihe und neu gelesenen Tags geprüft. Nach Wahl eines stabilen Takts auf A kann der Auto-DJ den Pegel auf B nochmals prüfen. Bei Nr. 10 folgt B nach 7,62 s mit Basswechsel. Im Stereo-Rendering +0,93 dB nach der Blende gegenüber davor und maximal 15 ms vor EQ. 172 Python- und 92 JS-Tests bestanden. Kein Neustart, kein Schreibzugriff auf MP3s. Nach regulärer Neuplanung im Stream gegenhören.

23.12.2026 · #160 · Präzisierung zu #159. Die Katalog-Cues ergeben für Messung 10 bei erneuter Planung cue=true. Die vier Takte später waren ein Offline-Vergleich ohne diesen Schutz. Der Auto-DJ lässt den Cue bestehen. Studio → Messverlauf → Nr. 10 → Im Inspector öffnen → Basis vorhören und +4 Takte (7,62 s) vergleichen. Die lokale Simulation behält Tempoverlauf und Basspunkt, verschiebt nur B und erhält einen separaten Bewertungsschlüssel. Bei gültiger Aufnahme des Tempoverlaufs sind auch +8 und +16 Takte verfügbar, sofern genügend Material vorhanden ist. Die Taktverschiebung basiert auf dem Katalogtempo. Sie ist keine erneute Beatmessung. Die laufende API liefert alle drei Einsätze, 90 JS- und 170 Python-Tests bestanden. Hörtest offen.

23.12.2026 · #159 · Auto-DJ und Studio prüfen bei leisem Intro zusätzlich 4, 8 und 16 Takte auf Deck B. Bei unklarer Phase, geschützten Mixpunkten oder ungeeigneter Struktur bleibt die bisherige Auswahl. Offline mit zehn aufgezeichneten Titelpaaren und Mixzeiten aus der Messreihe geprüft, ohne Rekonstruktion aller damaligen Metadaten. Nr. 10 startet vier Takte später. Stereo-RMS nach gegenüber vor der Blende von −7,77 auf +0,93 dB, maximale Abweichung vor EQ von 8 auf 15 ms. Kein Live-Nachweis. Nr. 2 überschreitet die erlaubte Verschlechterung der Phasenschätzung, Nr. 5 und 7 würden das Intro verlassen, Nr. 9 ohne sicheren Sync-Plan. 90 JS- und 170 Python-Tests bestanden. Kein Neustart und keine Änderung der Rotation. Bei nächster regulärer Aktivierung Intro und Phrasierung gegenhören.

23.12.2026 · #157, #158 · Messverlauf unterscheidet Pegel nach der Blende und Schwankungen in der Mitte. In der letzten Zehnerreihe lagen die Zwei-Sekunden-Fenster nach Nr. 2, 5, 7, 9 und 10 um 5,2 bis 7,7 dB unter dem jeweiligen Ausgangswert. Nr. 9 ohne Basswechsel. Ursache offen, keine Verstärkung geändert. Beim nächsten regulären Dashboard-Start die Anzeige mit den Messdaten kontrollieren. DJ-Sets lassen sich als unabhängiger Entwurf kopieren. Die Titelliste zeigt Einsätze ab Setbeginn inklusive Mixmarken und Überlappungen. 89 JS- und 170 Python-Tests bestanden. Sender und Dauertest unverändert.

23.12.2026 · Phase 2 · #156, #32 · Bibliothek → + DJ-Set → An DJ-Set anhängen. M3U8-Export mit lokalen Katalog-IDs, Reihenfolge, Mixmarken und Bass-Einstellungen. Lokale Lyrics beim Vorhören. Im separaten Dashboard 1’610 Laufzeiten, 7 einfache Texte und 1 zeitcodierter Text geprüft. 170 Python- und 89 JavaScript-Tests bestanden. Nach regulärem Dashboard-Neustart im Browser prüfen. Live-Sender und Dauertest blieben unverändert.

23.12.2026 · #155 · Pegelvergleich für die Auswahl naher Mixpunkte ohne Eingriff in die Verstärkung. 10 identische Titelpaare im Vorher-Nachher-Vergleich unverändert, bei weiteren 28 Paaren keine Auswahl aus Pegelgründen. Die automatische Auswahl ist synthetisch belegt. Bei neuen Hörproben den tatsächlichen Ausgang kontrollieren, insbesondere Messungen 2 und 5 mit über 4 dB Pegelunterschied. Sender und Dashboard bei nächster regulärer Wartung aktualisieren. 167 Python- und 86 JavaScript-Tests lokal bestanden.

23.12.2026 · #9, #10, #29 · Sendeplanprüfung mit synthetischen MP3s und simuliertem 48-Stunden-Ersatzbetrieb inklusive Sperren, Neustart, beschädigter Revision und Rückkehr. Der Live-Sender bleibt getrennt. Synchronisierte Lyrics liefern Zeit-Hinweise, automatische Gesangskorrektur nur mit beidseitigen Intervallmarken. Ein Titel mit auswertbaren Lyrics-Zeitpunkten und keine Intervalllisten unter 1’610 Titeln. Ressourcenmessung in docs/BETRIEB.md. 167 Python- und 85 JavaScript-Tests lokal bestanden.

23.12.2026 · #153 · Phrasenprüfung berücksichtigt aufeinanderfolgende Abschnittswechsel auf derselben Taktposition. 76 lokale Titel geprüft, davon 67 stabile Raster, 20 geschätzte Taktanfänge und ein eindeutiges 16-Takt-Muster. Kein echtes Paar für die automatische Phrasenblende in dieser Stichprobe. Anzeige der Schätzung über isolierte Dashboard-API geprüft. Neue Streammessung mix-probe-1797983890456692000.jsonl gestartet. #67 läuft seit 22.12.2026 23:33 MEZ.

23.12.2026 · #154 · ID3-Prüfung, Import und Audioanalyse geben ihre Sperren vor Fehlerantworten frei. Weitere Stichprobe #153 mit 60 Titeln, 53 stabile Raster und 18 geschätzte Taktanfänge. Kein sicher wiederkehrendes Phrasenmuster unter den strengen Kriterien. #67 weiterhin ohne Neustart prüfen.

23.12.2026 · #153, #28, #68 · Phrasenerkennung und Streampegel im Messverlauf. In 16 Titeln kein hinreichend sicheres Phrasenpaar. Synthetische Muster über 8, 16 und 32 Takte erkannt. Acht Stereo-Proben mit unterschiedlichen Tempi im Modus prefer ergaben sechs Basswechsel, eine weiche Blende und eine klassische Rückfallblende. Maximal 22 ms an den verwertbaren Punkten vor EQ bei den sieben adaptiven Proben. Kein Nachweis der hörbaren Phase am Ausgang. Neue Pegelmessung nach regulärem Start von Dashboard und Messreihe prüfen. #67 läuft weiter.

23.12.2026 · #152 · Der Auto-DJ verwendet bei der nächsten Planung passende lokale Analysen. Schätzungen der Takt-Eins aus Bassakzenten oder Abschnittswechseln bleiben unbestätigt. Stichprobe mit 16 Titeln, 14 nutzbare Raster, zwei geschätzte Taktanfänge. Bei nächster regulärer Aktualisierung von Dashboard und Sender Hörvergleich durchführen. Keine laufende Rotation ersetzt.

23.12.2026 · #151 · Die Bibliothek analysiert neue MP3s beim Import und bestehende Titel einzeln oder als stoppbare Auswahl. Lokale Schätzungen für Intro, Outro und Beatphase bleiben von ID3 und Sendeplan getrennt. Nach dem nächsten regulären Dashboard-Neustart im Browser prüfen. Den laufenden Dauertest weiterführen.

22.12.2026 · #150 · Qualitätsübersicht mit Filtern, stoppbarer Sammelprüfung und TagStudio-CSV. Erster lokaler Lauf ohne Lesefehler über 1’610 Titel. Bei allen fehlen für den aktuellen ID3-Leser ein verwertbares Beatgrid und ein expliziter Outro-Cue. 1’445 Titel mit allgemeinen Cues. Ergebnisse in quality-v1.sqlite3. Dashboard-API erst beim nächsten geplanten Start aktiv. Originale und Dauertest unverändert.

22.12.2026 · #149 · Lokaler MP3-Import mit separatem Importordner, ID3-Prüfung, TagStudio-Hinweisen und Schutz gegen bytegleiche Kopien. Auf separatem Dashboard mit synthetischer MP3 getestet. Der laufende Dauertest ab 23:33 Uhr bleibt unberührt. Import-API erst beim nächsten Dashboard-Start verfügbar. Keine automatische Aufnahme in die Rotation.

22.12.2026 · #148 · Messverlauf → Im Inspector öffnen → Mix vorhören. Ab dem hörbaren Wechsel ist die Bewertung der unveränderten Messung mit Plan-ID zugeordnet. «Im Studio speichern» sichert Startversatz und Beatphase mit der Bewertung. Die letzten 20 verknüpften Einträge stehen unter Hörbewertungen im Studio. Dashboard-Neustart für neue API erforderlich.

22.12.2026 · #147 · Im Messverlauf «Beatphase vor EQ» aufklappen. Die ersten drei Basswechsel der laufenden Reihe zeigen an fünf Positionen maximal 5, 6 und 2 ms geschätzten Versatz im Renderer. Der Startversatz im MP3-Stream ist separat. Automatische Ergänzung früherer Pläne ab Dashboard-Neustart, neue Protokolle ab nächstem Messstart.

22.12.2026 · #146 · Neue adaptive Beatmessungen speichern beide Taktraster, Basspunkt und Tempo-Rückführung. Nach Dashboard-Neustart ergänzt der Verlauf ältere Einträge bei exakt passendem Senderplan aus dem letzten MiB des lokalen Kanallogs. Messungen 1, 3 und 4 ergaben rechnerisch identische Wiedereinstiegspunkte. Akustische Abnahme offen. Laufende Prozesse unverändert.

22.12.2026 · #145 · Messverlauf → Im Inspector öffnen → Mix vorhören übernimmt die gespeicherte Blendenart. «Messung wiederherstellen» setzt Mixpunkte, Effekt und Beatverschiebung zurück. Kein Audiomitschnitt, keine exakte Reproduktion der Tempoautomatik. Bei fehlendem Modus klassische Vorschau mit Hinweis.

22.12.2026 · #144 · Im Studio nach Blendenart filtern und den Median der absoluten Startabweichung vergleichen. Ohne Modus bleibt der Vergleich ausgeblendet. Vor dem Dashboard-Neustart über «Messreihe laden» mit der aktuellen JSONL-Datei testen.

22.12.2026 · #143 · Live-Studio zeigt Startversatz mit Mittelmarke und maximaler absoluter Abweichung. Lokale Messdateien zeigen vorhandene Mixdaten direkt, der automatische Verlauf liefert Modus, BPM und Beats nach dem nächsten Dashboard-Start. Kein Neustart während der Messung.

22.12.2026 · #142 · Beatmessung über das Dashboard ab 3/10 fortgesetzt. Die separate 48-h-Messung endete nach 12 Werten. Der alte Tab 04 schreibt nur Zeitstempel. Repair-Dauertest.cmd im regulären Windows-Profil ausführen und danach python live_check.py --status prüfen. Live-Wiederanlauf und vollständige 48 Stunden stehen aus.

22.12.2026 · #141 · Beatmessung verwendet eine gemeinsame Sperre im Messordner. Der Monitor zeigt bis zum ersten Eintrag den Wartezustand. Bereits laufende ältere Messprozesse zuerst fertig messen lassen, auch wenn der Monitor «unterbrochen» meldet.

22.12.2026 · #140 Die erste separate Adaptive-Messreihe endete nach 127 gültigen Werten (2 h 6 min), ohne Wechsel der Quelle. Neue separate Messung ab 22:31 Uhr. Der Windows-Watchdog überwacht nach dem nächsten vollständigen Start auch den verwalteten Dauertest. Laufende manuelle Messungen bleiben eigenständig. Ein vollständiger 48-h-Nachweis steht aus.

22.12.2026 · #139 Die Beatmessung am adaptiven Hauptstream verwendet ab dem nächsten Messstart das gerenderte Titelpaar und vergleicht Deck B nach der Tempo-Rückführung. Ein identischer Live-Mitschnitt ergab mit den bisherigen Ankern −8,8 ms, mit der korrigierten Zeitbasis +0,5 ms. Das ist ein Test der Messmethode, keine nachträgliche Änderung der Audioqualität. Eine laufende alte Messreihe wird nicht umgeschrieben.

22.12.2026 · #136 Der lokale adaptive Hauptstream wurde erfolgreich aktiviert und am MP3-Signal überprüft. Liquidsoap bleibt auf /smart.mp3 verfügbar. #137 Der alte Dauertest schrieb nach dem Wechsel nur noch Zeitstempel. Separate Messreihe live-check-1797967393.jsonl ab 20:23 Uhr mit fünf gültigen Anfangswerten. Vor einer Bewertung python live_check.py --status prüfen. #138 Start-MusiCX-Adaptive.cmd ergänzt Tab 06 und prüft eine laufende Quelle vor dem Start. Neue Wiederanlaufsteuerung und Dauertestanzeige erst nach dem nächsten Start der betreffenden Prozesse aktiv. Windows-Kaltstart und automatischen Wiederanlauf nach Dashboard-Ausfall noch live prüfen. Bei laufendem Betrieb keinen Neustart erzwingen.

22.12.2026 · #136 Optionaler Hauptstream mit Icecast-Rückfall in Arbeit. Docker-Zugriff lokal verweigert. Die produktive Umschaltung und die isolierte Icecast-Probe stehen noch aus. Bei laufendem Testsender im Projektordner python pilot.py adaptive aufrufen. Der Befehl prüft zuerst auf Port 18003, aktualisiert bei Bedarf das verwaltete Dashboard und startet Icecast erst nach erfolgreicher Probe neu. Fenster für die Übertragung offen lassen. Strg+C beendet die Weiterleitung. Vollständiger Rückbau mit python pilot.py smart.

22.12.2026 · #135 python teststream_clock.py prüft die Testsender-Zeitachse am empfangenen MP3-Signal. Fünf Live-Stichproben über zwei Titel ergaben −26,8 bis −13,0 ms (Audio minus berechnete Position). Während des Basswechsels keine Wertung. Browserlatenz und Beatversatz sind separate Messgrössen. Hauptsender unverändert, Docker-Zugriff für #133 weiterhin offen.

22.12.2026 · #134 Now Playing, Miniplayer, Pegel und Mix Inspector folgen der aktiven Hörquelle. Der Testsender liefert eigene Titelpaare, Mixpunkte und Tempokurven. Die Playerzeit berücksichtigt Pufferpausen. Hauptprogramm und dessen Messprotokoll bleiben getrennt. Nach Dashboard-Update geöffnete Tabs neu laden.

22.12.2026 · #132 Monitoring mit 48-Stunden-Auswertung des Testsenders. Bestätigte Übergänge, Beatqualität, technische Rückfälle und CPU-Messdauer getrennt. Laufende CPU-Last erst ab dieser Version erfasst. #133 Im Live-Studio kann jeder Browser den Testsender bevorzugen. Die Umstellung des Icecast-Hauptmounts steht noch aus. Docker-Zugriff in dieser Sitzung verweigert.

22.12.2026 · #131 Testsender und MP3-Test schneiden auf Basis der dekodierten Samples. Bei einem Übergang mit Zeitstempellücken sank der maximale Versatz vor EQ von 60 auf 7 ms. Vier nachgerechnete Paare benötigten im Mittel rund 3,74 CPU-Sekunden statt 2,94 pro Übergang. Prüfung der Beatphase nach der Tempoanpassung vor der Freigabe. Hauptsender unverändert.

22.12.2026 · #130 Ladeanzeige für Live-Vorhören und Mixproben direkt am Button. Ein zweiter Klick bricht ab. Dashboard neu laden, kein Dienstneustart nötig.

22.12.2026 · #129 Der Dashboard-Dienst koordiniert das automatische Live-Vorhören über Browsergrenzen hinweg. Ein zweites Dashboard bleibt stumm. Play fordert die Übernahme an, der alte Player bestätigt den Stopp. Offene Dashboards einmal neu laden. Separate Hörerplayer und Messungen bleiben unabhängig.

22.12.2026 · #127 Lokaler Testkanal unter http://127.0.0.1:18081/musicx-test.mp3. Im Live-Studio starten/stoppen. Der Test beginnt etwa 24 s vor der nächsten Blende, folgt der Titelreihenfolge eigenständig und endet beim Dashboard-Neustart. MP3-Vergleich nach der ersten Blende. Messung vor EQ, keine Messung am Icecast-Ausgang. Unter Windows CPU in Prozent eines logischen Kerns und Spitzenwert des zugesicherten Speichers des Worker-Jobs. 48h und VPS-Test noch offen.

22.12.2026 · #126 Admin → Auto-DJ → «MP3-Test vorhören» rendert das aktuelle Sendepaar separat mit Node.js und FFmpeg. Stereo 44,1 kHz / 192 kbit/s. Vier Paare mit 124 ↔ 125 BPM dekodiert, klassische Ersatzblende bei fehlender Analyse geprüft. Keine Änderung an Liquidsoap. Nächster Schritt ist ein kontinuierlicher Teststream mit nahtloser Fortsetzung von Deck B.

22.12.2026 · #125 Auto-DJ-Pilot. Admin → Auto-DJ → «Basswechsel nach Beatqualität» speichern, im Live-Studio «Auto-DJ vorhören». Standard klassisch. Nur lokale Vorschau, Liquidsoap unverändert. Offline-Auswahl mit sync_audit.cjs --pilot (nach dem FFmpeg-Pfad) für zehn Paare ergab 8 direkte, 1 weichen Basswechsel und 1 klassische Blende. Noch offen sind Hörvergleich und senderseitige Umsetzung von Tempoverlauf und Basskurven.

22.12.2026 · #124 — Live-Serie abgeschlossen, 7 von 10 Startmessungen gültig, Median +16,5 ms. Inspector vergleicht bis zu 16 Mixvarianten. Bei Paar 1, 2 und 8 sank die maximale absolute Bassabweichung an fünf Punkten der offline gerenderten Sync-Hörprobe von 238 auf 14, 45 auf 4 und 239 auf 7 ms. Nr. 8 hatte keine verlässliche Live-Startmessung. Bei 9 und 10 keine geeignete Alternative. Musikalischer Hörvergleich offen. Keine Änderung am Sender.

22.12.2026 · #123 — Beim Öffnen von Dashboard oder Live Studio startet das Live-Vorhören einmal mit 50 %. Manueller Stopp bleibt bis zum nächsten Einstieg erhalten. Web Locks verhindern paralleles Live-Vorhören in mehreren Dashboard-Tabs, sofern unterstützt. Bei gesperrtem Autoplay zeigt der Miniplayer einen Hinweis. Mix-Hörproben bleiben manuell.

22.12.2026 · #121/#122 — Bassphase je Deck an fünf Stellen im Mix Inspector. A früher und B später getrennt um 1, 4 oder 8 ganze Takte für die Sync-Hörprobe wählbar. Messung 1 im Browser geprüft. Bei A −8 und B +8 Takten geschätzt maximal 11 ms zwischen den Decks. Musikalischer Hörvergleich offen. Keine Änderung der Sendung oder gespeicherter Mixpunkte.

22.12.2026 · #119/#120 — Messverlauf zeigt den Prozessstatus und kann die letzte unterbrochene lokale Serie im MusiCX-Terminal fortsetzen. Fortsetzung ab 7 von 10 über den Starter bestätigt. Bei Messung 1 zeigte die Offline-Analyse auf A an vier von fünf Stellen 236 ms neben dem Raster bei 124 BPM. Ein Gegenschlag ist möglich. Hörkontrolle vor jeder Korrektur. Die Streamwerte messen den Startversatz, keine musikalische Eins.

22.12.2026 · #116–118 — Messverlauf mit Filter, Median und Ziel bei neuen Reihen. Gespeicherte Mixpunkte lassen sich aus lokalen Titeln im Inspector rekonstruieren. Filter, Laden von Messung 3 und Rückkehr zu Live im Browser geprüft. Sync-Basswechsel folgt den korrigierten Takten von A. Noch keine Live-Freigabe. Vorher Taktanfänge anhand portabler ID3-Daten bestätigen, unsichere Paare zurückstellen, Sender-Rendering mit Hörprobe und Stream vergleichen sowie lückenlosen Dauertest nachweisen.

22.12.2026 · #115/#68 — Unterbrochene Live-Messung mit --resume fortsetzen. Drei gültige Werte (−24,5 / +3,5 / +36,5 ms) nach Abgleich der Icecast-Startzeit in eine neue Reihe übernommen. Keine automatische Korrektur. Bei unklarer Reihenfolge Übergang überspringen, bei Wechsel der Streamquelle abbrechen.

22.12.2026 · #114 — Studio schätzt die Beatphase vor dem Vorhören an fünf Stellen. 24 lokale Übergänge, 99 von 120 Messpunkten beidseitig auswertbar, davon 98 innerhalb von 20 ms zum Offline-Renderer. Fünf von sechs Stellen über 60 ms erkannt, eine unklar. Stichprobe zur Entwicklung, keine unabhängige Validierung. Keine Änderung am Sender.

22.12.2026 · #112/#113 — Icecast meldete während der fünf fehlenden Messwerte einen aktiven Mount mit reinem Interpretenfeld als Titel. Künftige Messungen unterscheiden fehlende Zuordnung, fehlenden Mount und Abfragefehler. Keine rückwirkende Wertung. Offline 24 Paare geprüft, 21 vergleichbar. Nach Sync fünf über 60 ms, davon drei nur an den Rändern, eines auch innen und ein unvollständiges Profil. Keine Live-Korrektur.

22.12.2026 · #111 — Studio hält auf Wunsch das Paar samt Taktkorrekturen bis zur Rückkehr zu Live oder zum Menüwechsel. Wechsel zwischen Mix und Sync startet die jeweilige Vorschau neu. #112 — Fünf fehlende Statuswerte im laufenden Dauertest von 13:01 bis 13:05 MEZ, gleiche Quelle davor und danach. Ursache offen.

22.12.2026 · #110/#109 — `python mp3_check.py datei.mp3` prüft die MP3 ohne Projekt oder Cache. Die bestätigte Eins bleibt bis zur Formatabstimmung mit TagStudio #492 offen. Keine Änderungen an Tags oder Sendebetrieb.

22.12.2026 · #108 — Studio schätzt die Eins über zwei Abschnitte und erlaubt eine getrennte Korrektur für A und B. In 64 geprüften Übergängen kein Paar mit beidseitig belastbarer Schätzung. Kein automatischer Wechsel im Sender. TagStudioSX-Issues 486 bis 491 zur Analyse, Korrektur, Übergabe und zum Prüfprofil MusiCX Track erfasst, noch offen.

22.12.2026 · #107/#101 — Separater 4/4-Prüfplan über python bar_plan.py. 556 Übergänge, 277 Vorschläge, 255 unsichere Raster und 24 Standardfälle. 59 von 234 rasterseitig vergleichbaren alten Beat-Blenden um zwei Schläge versetzt. TagStudio first ist keine bestätigte musikalische Eins. 122 Kandidaten benötigen Tempoanpassung. Vor Live-Übernahme Taktanfänge und Sender-Rendering prüfen. Keine Änderung an mix.json.

22.12.2026 · #106/#68/#102 — Offline-Vergleich mit 48 Übergängen aus dem lokalen Puffer (32 + 16 weitere, je zur Hälfte schneller und langsamer). 39 vollständig messbar, 32 verbessert, 6 verschlechtert, 1 unverändert. Median der grössten absoluten Abweichung je Paar 44 → 17 ms. Alle 7 Fälle über 60 ms nach Sync waren bereits vorher auffällig. Bassimpulse belegen keine musikalische Eins. Nächster Schritt: problematische Raster und Hörbeispiele gezielt vergleichen. Keine Aktivierung im Sender.

22.12.2026 · #105 — Jeder neue Vorhörstart setzt den lokalen Regler auf 50 %. Laufende Wiedergabe bleibt regelbar, Set-Pause behält den gewählten Wert.

22.12.2026 · #103/#104 — Mix Inspector bindet die Hörprobe an die lokale Audioausgabe und hält beide Decks beim Live-Wechsel bis zum Fensterrand. Live-Zeit bleibt geschätzt. 44 Studio-Tests erfolgreich.

22.12.2026 · #101/#102 — Studio mit separater Sync-Hörprobe. Taktursprung, Deck-B-Korrektur, lokale Bassimpulse und tonhöhenschonende Tempoanpassung mit sanfter Rückkehr. Hörvergleich und Übertragung auf den Sender offen, Dauertest unverändert.

22.12.2026 · #68 — Ab der nächsten Messreihe deckweise Ersatzmesspunkte und Ablehnungsgrund im JSONL. Zwei eindeutige Treffer pro Deck und maximal 5 ms Abweichung bleiben Pflicht. Laufende Messung unverändert.

22.12.2026 · #99/#100 — Lokaler Admin-Neustart mit separatem Watchdog für verwaltete Dashboard- und Player-Prozesse. Aktivierung über Restart-Dashboard.cmd, danach lokalen Neustart und Ausfall prüfen. Kein Senderneustart.

22.12.2026 · #98 — Systeminformationen im Monitoring. Für ältere Dienste Restart-Dashboard.cmd einmal ausführen. Sender und Messungen bleiben aktiv.

22.12.2026 · #97 — Einheitliche Dropdowns im Dashboard. Auswahl per Tastatur, lange Genres und schmale Ansichten im Browser geprüft. Browser ohne anpassbare Auswahllisten verwenden beim Öffnen die Systemdarstellung.

22.12.2026 · #94–96 — Monatsbudget mit Zählrichtung, Verkehrsvolumen je Zeitraum und gesamt, Systemtyp und Kerne. Dashboard-Dienst für serverseitige Speicherung neu starten. Vorschau und Balken lokal geprüft, Linux-VPS noch offen.

22.12.2026 · #93 — Miniplayer verwendet ab dem Laden dieselbe zentrierte Grafik wie nach dem Stoppen. Im Browser bei Menüwechsel und auf schmalem Bildschirm geprüft.

22.12.2026 · #92 — Getrennte Menüansichten mit fixierter Kopfzeile und gemeinsamem Miniplayer. Alle zehn Ansichten, stummes Vorhören und Dashboard-Rücksprung lokal geprüft. Kopfzeile bleibt bei 375 und 1280 Pixel Breite sichtbar.

22.12.2026 · #91 — Wiederholter Start prüft den Smart-Stream, Dienste und Messprozesse. Vorhandene Dienste ohne eigenen Tab erhalten Statusanzeigen im selben Terminalfenster. 14 lokale Startertests bestanden.

22.12.2026 · #90 — Windows-Starter mit fünf CMD-Tabs und automatischem Dashboard-Aufruf. CMD-Aufrufe isoliert geprüft. Sichtbare Tabs und Docker-Start im Benutzerkonto noch zu prüfen.

22.12.2026 · #86–89 — Monitoring mit Stream- und Titelverlauf, Datenraten, Ressourcen und lokaler Herkunftskarte. Pegelzahlen optional. Live-Status und Pegelschalter im Browser geprüft. Dashboard und Player für die neuen Messdaten separat neu starten, Sender weiterlaufen lassen.

22.12.2026 · #85 — Windows-Start und -Stopp per Doppelklick. Isolierter Prozesslauf mit simuliertem Sender geprüft, echter Docker-Start noch offen.

**22.12.2026 · #82–84** — Grafischer Set-Editor unter `#sets` mit Zeitachse, verschiebbaren Mixmarken, BPM- und Camelot-Vergleich, lokalen Übergangspresets und durchgehender Web-Audio-Vorschau. Stummer Test mit drei Ausschnitten und zwei Basswechseln erfolgreich. Hörprobe und längere Sets noch offen. Sender unverändert.

**22.12.2026 · #37–39** — Lokale DJ-Sets mit M3U/M3U8, MusiCX- und VLC-Zeitmarken, manueller Katalogzuordnung, Wellenformen, Mixvorschau und Kopie in den Wochenplan. 27 Studio-Tests bestanden. Browser-Test mit synthetischer Playlist, fehlenden Einträgen, Zuordnung, Neuladen und Übergabe von 6:02 min erfolgreich. Vorschau stumm geprüft. Ausstrahlung und Rückkehr zum Auto-DJ noch offen. #67 unverändert.

**22.12.2026 · #45** — Lokaler Wochenplan mit wiederkehrenden Profilen, DJ-Set-Kopien aus der Warteschlange, Konfliktprüfung und Schweizer Zeitumstellung. 22 Studio-Tests bestanden. Browser-Test mit Nachtfenster, Neuladen, Folgewoche, Konflikt, Set-Übernahme und mobiler Breite. Automatische Ausstrahlung offen. #67 unverändert.

**22.12.2026 · #44** — Sendeplan und Warteschlange teilen einen lokalen Entwurf. Zwei Decks, Zeitachse mit vier Zoomstufen, Mixbereiche, Live-Position und geschützte Plätze. 18 Studio-Tests bestanden, inklusive Schweizer Tageswechsel. Browser-Test auf Desktop und 375 px, Titelwechsel, Verschieben per Schaltfläche und Rückgängig über beide Ansichten geprüft. Nach dem ersten Übergang weiterhin 4 s als Schätzung. Keine Live-Übernahme, #67 läuft unverändert.

**22.12.2026 · #43** — Warteschlange als lokaler Entwurf mit Suche, Verschieben, Einfügen, Entfernen, Rückgängig und Mixvorschau. Laufender und drei angekündigte Titel geschützt. 16 Studio-Tests bestanden. Im Browser Reihenfolge per Pfeil, Neuladen, Einfügen, Rücknahme, schmale Ansicht und stumme Vorschau geprüft. Live-Übernahme und Neuberechnung realer Mixpunkte und Reserve offen. #67 unverändert. #74 abgeschlossen, sieben von zehn Messungen zuverlässig, Median +17 ms, Bereich −10 bis +59,5 ms. Keine pauschale Korrektur aktiviert.

**22.12.2026 · #79–81** — Mix Inspector mit Timingampel, Gründen zur Blendenlänge, Warnung bei spätem Outro und Hörbewertung mit Mehrfachauswahl. 13 Studio-Tests, sieben Probe-Tests, fünf Smartmix-Tests und SQLite-Test lokal bestanden. Browser-Test mit Neuladen und Rücknahme der Bewertung erfolgreich. Lokale HTTP-Tests durch Windows-Socketrechte blockiert, in CI prüfen. Kein Neustart während #67. Gemeinsame Auswertung erst mit aktualisiertem Dashboard. Neue Messreihen enthalten Paar und Mixzeiten. Die laufende Reihe bleibt ohne Paarzuordnung.

**22.12.2026 · #77, #78** — Mix Inspector mit fünf lokalen Übergängen, sieben Bassmodi, Kurven, Cue-Marken, Hörbewertung und separatem Messwert. Elf Studio- und fünf Smartmix-Tests bestanden. Auswahl und Bassvorschau stumm im Browser geprüft. Hörtest und Echo-Scratch offen. Während #67 und #74 keinen Dienst neu starten. Bis zum nächsten Dashboard-Start die Messreihe manuell laden. Danach liefert der Status zusätzlich die letzte Messung und die Analyse von Deck B.

**22.12.2026 · #42** — Im Live Studio lassen sich Blendenbeginn, Länge und Einstieg pro Titelpaar lokal vergleichen. Sieben Studio-Tests bestanden. Im Browser Sperre bei ungültiger Blende, Speicherung nach Neuladen und Zurücksetzen geprüft. Hörvergleich offen. #67 und #74 laufen unverändert weiter. Vier zuverlässige Messungen von +12,5 bis +34 ms, keine automatische Korrektur.

**22.12.2026 · #34, #40, #41** — Live Studio mit passiver Signalanzeige, zwei Wellenformen und lokaler Mixvorschau. Im Browser bei Lautstärke null geprüft. Hörvergleich noch offen. Laufende Messungen unverändert, die ersten zwei zuverlässigen Werte der Serie liegen bei +34 und +26,5 ms. Keine Korrektur im Sendebetrieb aktiviert.

**22.12.2026 · #76** — Zeitangaben kompakt unter der Playersteuerung. Desktop, schmale Ansicht und iFrame im Browser geprüft. Neuladen genügt.

**22.12.2026 · #75** — Vorgabe von Markus: Spätestens am Outro-Cue mit der Blende beginnen. Beim beanstandeten 128→124-BPM-Wechsel lag keine benannte Outro-Marke vor. Analyse 5:32, vorheriger Start 5:50,4. Offline-Test mit 558 Paaren und rund 48 h 49 min effektiver Reserve. Den laufenden 48-Stunden-Test unverändert lassen. Erst nach dessen Auswertung den neuen Plan aktivieren, den Puffer prüfen und gegenhören. Die laufende Messserie #74 überspringt Standardblenden.

**22.12.2026 · #30, #31, #68, #74** — Erste zuverlässige Messung am laufenden Sender ergab +23 ms für Deck B. Keine automatische Korrektur aktiviert. Messreihe über `python stream_probe.py --count 10`. Dashboard mit Live-Abgleich und Countdown im Browser geprüft. Für die neue Zeit-API des Hörerplayers nur `player.py` neu starten und die Darstellung im iFrame prüfen. Sender und #67 weiterlaufen lassen.

**22.12.2026 · #73** — FFmpeg über WindowsApps schlug in der isolierten Sitzung mit 1920 fehl. Die korrigierte Probe konnte über den installierten DJOID-Decoder beide lokalen MP3-Kopien lesen. Bei Icecast bleibt 10013 in der isolierten Sitzung. Die erste Live-Messung ist erfolgt. #67 läuft separat, die ersten 17 Stichproben zeigen eine Pufferzunahme und keine Lücken.

**22.12.2026 · #68 und #67** — CI 7854eeb mit vier identischen MP3-Paaren, 127 BPM, 32 Beats. Referenzen jeweils +20 ms, bei Cue-In +20 ms jeweils −5 ms. Keine pauschale Korrektur aktiviert. Lokale Gegenprobe mit drei Paaren und FFmpeg ergab maximal 0,2 ms Abweichung vom künstlichen Versatz. Nächster Schritt ist die Messung am laufenden Sender mit `python stream_probe.py` in einer separaten lokalen Konsole. #67 läuft seit 01:38 MEZ. Bis zur Auswertung am 24.12. ab 01:39 MEZ den Sender und die Testprozesse weiterlaufen lassen.

**22.12.2026 · #68** — `python pilot.py test` prüft den Deckversatz am Icecast-Ausgang mit WAV und MP3. Im CI-Protokoll nach `deck B minus A` suchen. Die Prüfung nutzt synthetische Quellen und berührt den laufenden Sender nicht.

**Einstieg für den nächsten Chat** — Im Projekt MusiCX – AI Musikstreaming auf Deutsch mit Schweizer Rechtschreibung weiterarbeiten. Zuerst `AGENTS.md` und diese Datei im Branch `feature/musicx-pilot` lesen. Weitere Dokumente nur nach Bedarf laden. [PR #8](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/pull/8) ist offen. Vor Änderungen den aktuellen Branchstand und die lokalen Dateien vergleichen. Der lokale Projektordner ist kein vollständiger Git-Checkout.

## Wo wir stehen

Der lokale Sender lief bei der Übergabe im Modus **MusiCX Smart**. Dashboard und separater Hörerplayer waren erreichbar. Bereits geprüft wurde der [Player mit iFrame](PLAYER.md) (#24–25). Die Wiedergabe, das aktuelle Cover und die eingebettete Vorschau wurden im Browser geprüft. Es gibt keine öffentliche Stream-Adresse. GitHub Pages dient der Projektinformation.

**Priorität #68** — Markus hört bei mehreren Wechseln unsynchrones Beatmatching. Die Offline-Prüfung vergleicht jetzt Varianten. Als Nächstes die konkreten Wechsel im Sendesignal zeitlich mit den beiden Quellen abgleichen. Keine automatische Verschiebung auf Basis unsicherer Impulse.

**Phase 1 · 22.12.2026** — #26–28, #67 sind auf dem Pilotbranch umgesetzt bzw. in Prüfung. Die Auswertung der Quellkopien mit `python mix_audit.py --samples 12` ist im Projektstand zusammengefasst. Der bestehende Dashboard-Prozess muss für die neuen Begründungen neu geladen werden. Den Sender weiterlaufen lassen. `python live_check.py` benötigt Zugriff auf lokales Icecast. Markus hat den Lauf in der lokalen PowerShell gestartet. #29 bleibt offen. Neue Planung #30–66 und #69–72 im GitHub-Backlog, darunter Titelzeiten, Lyrics, Live-Signal und DJ-Sets.

**Empfohlener Wiedereinstieg** — Zuerst den laufenden Sender prüfen. Den Hörvergleich für mehrere intelligente Übergänge und den Puffer im Dauerbetrieb fortsetzen. Die 50-Stunden-Simulation ersetzt keinen 48-Stunden-Livetest. Bei einer Blende wurden nach der Korrektur 14,98 von 15 Sekunden gemessen. Damit ist die Länge für diesen Wechsel bestätigt. Die tatsächliche Beatphase bleibt gesondert zu prüfen.

## Betrieb

| Dienst | Adresse | Start bei Bedarf |
| --- | --- | --- |
| Liquidsoap und Icecast | [MP3](http://127.0.0.1:18000/musicx.mp3) | Docker Desktop, dann `python pilot.py smart` |
| Dashboard und Planer | [Auto-DJ](http://127.0.0.1:18081/#autodj) | `python dashboard.py` |
| Hörerseite | [Player](http://127.0.0.1:18082/) · [iFrame](http://127.0.0.1:18082/embed) | `python player.py` |

Die Python-Server in separaten PowerShell-Fenstern laufen lassen. Der Dashboard-Prozess ergänzt den Plan auch bei geschlossenem Browser. Ein Senderneustart unterbricht die Wiedergabe. Bei Docker-Zugriffsfehlern der isolierten Sitzung funktionierte die normale PowerShell des Benutzers. Den bestehenden Katalog über `music_library.load()` finden. Musik, Metadaten, Cache und Zugangsdaten bleiben lokal. Originale unverändert lassen.

## Entscheidungen und Grenzen

- TagStudioSX bleibt für die Musikpflege zuständig. MusiCX liest dessen Wellenformcache und prüft das Beatgrid lokal mit FFmpeg. Dafür war keine Änderung an TagStudioSX nötig.
- [Auto-DJ](AUTO-DJ.md) plant mit Reserve für 48 Stunden. Tagesprofile, Camelot, maximal vier BPM Unterschied und sechs Titel Interpretenabstand. Bei unsicherer Analyse vier Sekunden Standardblende. Kein Time-Stretching.
- Lokal `python -m unittest discover -s tests`. Vor dem nächsten Schritt Status von PR und CI neu prüfen.
- #9 und #10 sind als isolierte lokale Simulation umgesetzt. Keine Freigabe für Merge, Release oder öffentlichen Sendebetrieb. [Projektstand](PROJEKTSTAND.md)
