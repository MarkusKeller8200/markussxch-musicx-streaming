# MusiCXtream

[DS918+ mit HTTPS](docs/pruefung/DS918-HTTPS.md) · Installation, Netzwerkkonfiguration, Wiederanlauf und Hörtest. [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284), [#62](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/62)

[![MusiCXtream – Musik planen. Radio senden.](site/social-preview.jpg)](https://markuskeller8200.github.io/markussxch-musicx-streaming/)

[Releaseplan 0.10.0 und 0.11.0](docs/plan/RELEASEPLAN-010-011.md) · Der Player prüft beim Puffern erneut, ob die Musik weiterläuft. Nach einem Netzwechsel lädt er die Titelanzeige neu. Tests am Mobilgerät und in der Einbettung stehen aus. [#64](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/64), [#63](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/63)

Der isolierte Docker-Test prüft 1, 10, 50 und 100 Hörer, die Ablehnung des 101. Hörers und den Zugriff auf den Monitor. [#205](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/205)

[Importprüfung](tests/test_nas_early.py) · Der NAS-Test prüft die Zwischenpläne mit 20 und 40 Titeln und die Übergabe aller 45 Testtitel an den Auto-DJ. [#291](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/291) · [#289](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/289)

Der NAS-Auto-DJ plant bis zu 96 Stunden im Voraus. Bei kurzen Titeln erneuert er den Plan früher, damit möglichst 48 Stunden übrig bleiben. [#300](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/300)

Auf der Synology startet die erste Musikrotation ab 20 geprüften, gültigen Titeln. Der Import läuft weiter. [#291](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/291)

Der Synology-Download `docker-compose.yml` startet den Sender, prüft neue MP3s und zeigt den Fortschritt im Sendemonitor. [#289](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/289) [Installation](DS918.md)

Nach einem stabilen Release prüft GitHub die Images und lädt sie als app-, icecast- und reserve-Tags mit Versionsnummer nach make8180/musicxtream. [#287](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/287)

Das DS918-Importpaket enthält alle drei Images für sieben Dienste. Ein lokaler Build entfällt. [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284)

[Synology DS918+ einrichten](DS918.md) · Die DS918+ erhält ein lokales Docker-Startskript. Bitrate und Auto-DJ lassen sich einstellen. [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284), [#202](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/202)

[Offline-Transfer](docs/INSTALLATION.md#offline-transfer-des-lokalen-builds) · Die sieben Standalone-Images lassen sich für Linux auf x86-64 als geprüftes Paket übertragen. [#201](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/201)

[Lokale Ersteinrichtung](docs/INSTALLATION.md#lokale-ersteinrichtung) · Der lokale Einrichtungsassistent prüft Musikordner und Speicher, setzt abgebrochene Eingaben fort und schützt das erste Administratorkonto mit einem Einmalcode. [#202](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/202)

**[Installation und Update](docs/INSTALLATION.md)** · Öffne «Hilfe zur Ansicht» im lokalen Dashboard oder die [Installationshilfe](http://127.0.0.1:18081/?hilfe=installation#info). Für Fehler oder Ideen kannst du [einen Bericht vorbereiten](http://127.0.0.1:18081/?hilfe=feedback#info). Der Text bleibt lokal, bis du ihn selbst weitergibst.

**Studioportal** · [Konten, DJ-Sets und Wochenpläne getrennt wiederherstellen](docs/INSTALLATION.md#portal-getrennt-sichern)

**Standalone-Testbetrieb** · [Verbindungen, Monitoring und Neustart prüfen](docs/plan/STANDALONE.md#betrieb-im-isolierten-testnetz)

**Version 0.9.0 · KI-Moderation und Musikredaktion** · [Was ist neu?](https://markuskeller8200.github.io/markussxch-musicx-streaming/#v0.9.0)

Im Live Studio kannst du eine Ansage für den nächsten Titel schreiben und mit einer Stimme deines Geräts anhören. Auch Wetter, Nachrichten und Uhrzeit kannst du testen. Nur du hörst die Probe. In der Warteschlange kannst du dir Lieder zu einem Thema vorschlagen lassen. Du kannst die Reihenfolge ändern und Lieder entfernen. Erst wenn du die Auswahl übernimmst, ändert sich dein Entwurf.

**Live-Einspeisung und Sendebetrieb** · [Mixxx und VirtualDJ einrichten und die geführte Hörprobe starten](docs/pruefung/LIVE-080.md) · [Kennungen und feste Einspielzeiten lokal testen](docs/pruefung/EINSPIELUNGEN-080.md)

**[Fremdstream planen](docs/pruefung/FREMDSTREAM-080.md)** · Einmalige und wöchentliche Entwürfe mit zwei Pflicht-Jingles. Der Labortest wählt den nächsten Termin nach der Uhrzeit in Zürich und spielt zwei lokale WAV-Jingles um eine eigene HTTPS-Testquelle. Admins können den Pilotplan separat freigeben und zurückziehen. Das Speichern startet keine Ausstrahlung.

**Update für DJs** · [DJ-Profile aus der ersten Testversion neu einrichten](docs/pruefung/LIVE-080.md#update-der-ersten-testversion). Die Passworteingabe bleibt verborgen.

**Portal mit Anmeldung** · [Docker-Zugänge, Konten und HTTPS einrichten](docs/pruefung/PORTAL-060.md#docker-mit-getrennten-https-zugängen). Der Player bleibt unabhängig erreichbar. Die lokalen HTTP-Dienste des bisherigen Piloten bitte nicht öffentlich freigeben.

Bei ausgefallener Hauptquelle zeigt das Dashboard die Titel des laufenden Smart-Streams, auch wenn Icecast den leeren Hauptanschluss noch auflistet.

Die Dauertests für NAS und VPS melden fehlende Hörerlast, Lücken im Playerstatus und Prozessabbrüche wegen Speichermangels. [Betriebsprüfung](docs/pruefung/BETRIEB-070.md)

**Im Dashboard** · Klicke links unten auf die Versionsnummer oder öffne [Versionshinweise](http://127.0.0.1:18081/#releases). Die Texte liegen lokal vor. [DJ-Sets und Wochenplan prüfen](docs/pruefung/DJ-SETS-060.md).

**Musik importieren** · Eigene MP3-Dateien und ZIP-Downloads aus Suno in der Bibliothek auswählen. Bei DJ.Studio meldet der Set-Editor abweichende Titellängen. [Formate und Grenzen](docs/SCHNITTSTELLEN.md#playlist-import).

**DJ-Sets im Browser** · Du kannst einen [einzelnen Termin für den Standalone-Controller exportieren](docs/AUTO-DJ.md#einen-sendeblock-an-den-standalone-controller-übergeben). Bei «Quelle» TagStudioSX oder DJ.Studio wählen und die M3U8-Datei importieren. Gespeicherte Sets lassen sich direkt im Wochenplan vorhören. [Formate und Grenzen](docs/SCHNITTSTELLEN.md#playlist-import). Der Wochenplan zeigt, wie viel Zeit nach dem Set bleibt. Öffne ein Set erneut, wenn ein fehlender Titel wieder in der Bibliothek ist. Die Mixmarken bleiben erhalten. Nach dem Neuladen kannst du die letzte Änderung rückgängig machen, sofern der Browser genug Speicher hat. [Prüfanleitung](docs/pruefung/DJ-SETS-060.md).

[Versionen in Einfacher Sprache](https://markuskeller8200.github.io/markussxch-musicx-streaming/#versionen) · [0.7.0 testen](docs/pruefung/BETRIEB-070.md) · Hilfe öffnen, Sender überwachen und Ausfälle prüfen.

**Seit 0.4.0** · Die Musikbibliothek zeigt importierte Titel auch dann an, wenn der lokale Analysespeicher nicht lesbar ist. Nach einem fehlerhaften Eintrag kannst du die betroffene Datei mit «Audio prüfen» erneut analysieren. Die Originaldatei bleibt unverändert.

**Entscheid vom 24.12.2026** · 0.3.1 umfasst die Softwareabnahme. Im Standalone-Betrieb genügt der lesende Sendemonitor mit Player-Link. Import und Planfreigabe bleiben lokal. Die Projektleitung hat #194 und #195 zum Abschluss freigegeben. Für den vollständigen Offline-Test, den Windows-Rückweg und die Hörprobe mit eigenen Titeln liegen keine separaten Testprotokolle vor. Der NAS-Vergleich (#196) und die bedarfsabhängige VPS-Prüfung (#180) wurden am 25.12.2026 zunächst auf 0.5.0 und anschliessend auf 0.6.0 verschoben. Beide Tests sind jetzt in [0.11.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/15) eingeplant. Für den 72-Stunden-Test gelten mindestens zehn gleichzeitige Hörer, mit 48 Stunden ohne Core und Arbeitsrechner.

Im isolierten [Netzwerktest](docs/pruefung/BETRIEB-070.md) verliert nur der Test-Controller seine Verbindung. Der Sender muss zwei Titel weiterspielen und seine Ereignisse später übermitteln.

[Ersatzsender im isolierten Netz prüfen](docs/pruefung/ERSATZSENDER-070.md) · Der Standalone-Sender begrenzt Wiederverbindungsversuche. Der Docker-Test prüft einen zweiten Senderprozess mit eigenem Plan am selben Icecast-Endpunkt. Der Test auf zwei physischen Geräten steht aus.

[Standalone auf NAS oder Linux testen](docs/pruefung/NAS-PILOT.md) · Testmusik erzeugen, Sendemonitor und Ersatzton prüfen und Lastmessungen vergleichen.

**Hilfe im Dashboard** · Mit «Hilfe zur Ansicht» kannst du während der Wiedergabe nachschlagen. «Zurück» schliesst die Hilfe und lässt die aktuelle Ansicht geöffnet.

**Hilfe beim Radiohören** · Öffne im Player «Hilfe, Betreiber & Datenschutz» oder in der Einbettung «Info». Dort findest du Hinweise zu Ton und Verbindung. Die [Prüfanleitung für 0.7.0](docs/pruefung/BETRIEB-070.md) beschreibt die getrennten Tests von Sender, Player und Dashboard.

**[Betreiberangaben und Sendermarke](docs/SENDERANGABEN.md)** · Öffentlich sichtbare Texte, Logo und Farben lokal pflegen. Den Stand vor der Freigabe in «Hilfe & Info» und auf der Infoseite des Players prüfen.

**[Version 0.7.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/releases/tag/v0.7.0)** · [Standalone installieren und testen](docs/plan/STANDALONE.md) · [API v1](docs/API.md) · Im Dashboard zeigt «Hilfe & Info» Version, Änderungen und Lizenzen.

Bisher MusiCX Streaming · [Wortmarke und Gestaltung](docs/BRANDING.md) · [Self-Hosting, NAS und VPS (Konzept)](docs/KONZEPT-SELF-HOSTING.md)

Dieses Repository enthält die Programmplanung (Core) und die eigenständige Ausspielung (Streaming). TagStudioSX verwaltet die Originaldateien. Der lokale Pilot kann Titel selbst auswählen. Für die Übergabe eines freigegebenen Programms gibt es einen isolierten Test.

[Core-Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/core/) · [Streaming-Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/) · [Gesamtkonzept](docs/CORE.md) · [Archiv des bisherigen Core-Projekts](docs/archiv/core/README.md)

### Bibliothek und DJ-Sets

In der [Bibliothek](http://127.0.0.1:18081/#library) Titel mit «+ DJ-Set» auswählen und gemeinsam an den Entwurf anhängen. Im [Set-Editor](http://127.0.0.1:18081/#sets) die Reihenfolge prüfen und als MusiCX-M3U8 mit Mixmarken sichern. Beim Vorhören in der Bibliothek sind eingebettete Liedtexte verfügbar. [Bedienung und Austauschformat](docs/MUSIKBIBLIOTHEK.md).

### Windows-Start und Dauertest

`Repair-Dauertest.cmd` prüft den Stream und öffnet bei veralteter oder fehlender Messung Tab 04. Nach einem abgeschlossenen Fehlversuch beginnt eine neue Messreihe nur mit aktiver Hauptquelle und mindestens 48 Stunden Reserve. Die alte Datei bleibt erhalten. Bei laufender Messung, vorgemerktem Wiederanlauf oder bestandenem Lauf erfolgt kein Neustart. Nur ein verwalteter Altprozess, der zuletzt zweimal lediglich Zeitstempel schrieb, wird dafür beendet. Manuelle Tests bleiben aktiv. Mit `python live_check.py --status` nach einer Minute die Anzahl der Messpunkte und die Quelle kontrollieren. Nach einer Lücke über 90 Sekunden beginnt der 48-Stunden-Nachweis von vorn.

`Start-MusiCX-Adaptive.cmd` startet bei Bedarf den Smart-Sender, das Dashboard und den Player. Tab 06 übernimmt den adaptiven Betrieb. Die Messungen starten nach der Umschaltung. Bei bereits aktiver Quelle bleibt die vorhandene Weiterleitung bestehen. Ihr Fenster muss offen bleiben. Der bisherige Starter `Start-MusiCX.cmd` bleibt verfügbar.

Bei einer vorgesehenen Standardblende zeigt der Testsender den Grund an. Die Blende zählt bei adaptiver Auswahl weiterhin als Ersatz, die Fehlerzahl bleibt unverändert. Fehlende Analysen und veraltete Mixdaten bleiben prüfbar.

Bei einem Ausfall des Testsenders versucht die neue Weiterleitung höchstens dreimal in fünf Minuten einen Wiederanlauf, mit mindestens 30 Sekunden Abstand. Ein bewusster Stopp im Studio bleibt auch nach einem Dashboard-Neustart wirksam. Mit «Testsender starten» wird die Pause aufgehoben. Bei geschlossenem Tab 06 endet die Überwachung der Quelle. Der bisherige Dashboard-Watchdog überwacht Dashboard und Player separat.

Der Windows-Watchdog prüft zusätzlich, ob ein über den Starter verwalteter Dauertest unerwartet beendet wurde. Er setzt ein vollständiges, fehlerfreies Protokoll mit derselben Quelle innerhalb von 90 Sekunden fort. Bei grösseren Lücken beginnt eine neue Messdatei. Das alte Protokoll bleibt erhalten. Höchstens drei Wiederanläufe pro fünf Minuten. Ein reguläres Testende, Strg+C und `Stop-MusiCX.cmd` beenden die Überwachung dieser Messung. Ein manuell gestartetes `python live_check.py` läuft unabhängig vom Watchdog.

`python live_check.py --status` liest die zuletzt begonnene Messreihe. Das Monitoring zeigt unabhängig vom gewählten Diagrammzeitraum den Fortschritt der 48-Stunden-Prüfung, fehlende Werte, Messlücken und Ersatzbetrieb. Ein Quellenwechsel, eine Lücke von mehr als 90 Sekunden oder eine Messung auf der Ersatzquelle verhindert ein bestandenes Ergebnis. Der Test prüft Sendeplan und Quellenstatus. Die Audioqualität wird separat gemessen.

### Adaptive Engine am Hauptstream testen (#136)

Voraussetzungen sind Docker Desktop mit Linux-Containern, lokales FFmpeg, ein laufender Smart-Sender und das Dashboard. Die Übertragung bleibt lokal. Für die Probe muss ein Hörplatz am Testsender frei sein.

- Bei laufendem Testsender startet `python pilot.py rehearse` ein separates Compose-Projekt auf 127.0.0.1:18003. Ein einzelner Hörer muss erst die MP3-Daten der Engine, dann einen 440-Hz-Ersatzton und anschliessend wieder die Engine empfangen. Das Projekt wird danach abgebaut.
- `python pilot.py adaptive` überspringt eine laufende adaptive Quelle. Bei einer neuen Aktivierung startet der Befehl bei Bedarf den Testsender und führt die Probe durch. Bei Erfolg wird bei Bedarf das verwaltete Dashboard samt Testsender neu gestartet. Der anschliessende Umbau von Icecast unterbricht bestehende Verbindungen kurz. Player gegebenenfalls neu verbinden. Bei fehlgeschlagener Probe bleibt der Hauptsender unverändert.
- Das Terminal offen lassen. Die Weiterleitung übernimmt die MP3-Daten des lokalen Testsenders ohne weiteren Encoder. Die Hör-URL bleibt [musicx.mp3](http://127.0.0.1:18000/musicx.mp3). Liquidsoap sendet parallel auf `/smart.mp3`. Bei Abbruch der Engine übernimmt diese Quelle, die Weiterleitung versucht es nach zehn Sekunden erneut. Bei getrennten Zeitachsen kann der Titel springen. Der Rückfall schützt nicht vor dem Ausfall von Icecast selbst.
- Mit Strg+C die Weiterleitung beenden und Liquidsoap als Ersatz aktiv lassen. Mit `python pilot.py smart` anschliessend die ursprüngliche Konfiguration wiederherstellen. Das startet die Container erneut. Der normale Windows-Start aktiviert die Weiterleitung nicht automatisch.

**Testsender im Alltag** · Im Live-Studio «In diesem Browser beim Vorhören den Testsender bevorzugen» aktivieren. Die Wahl bleibt beim Menüwechsel und beim nächsten Start erhalten. Bei inaktivem Testkanal startet der Hauptsender. Now Playing, Miniplayer, Signal und Mix Inspector folgen dem aktiven Sender. Im Teststream laufen Spielzeit und Mix-Countdown mit der Playerzeit. Bei Pufferpausen bleibt die Anzeige stehen. Ohne Wiedergabe erscheint das Hauptprogramm. Die Icecast-URL bleibt unverändert.

**Beatmessung am Hauptstream** · `python stream_probe.py --count 10` verwendet bei MusiCX Adaptive die tatsächlich gerenderten Mixpunkte des Dashboard-Dienstes. Zwei Audiostellen vor dem Mix und zwei nach der Rückkehr zum Originaltempo bestimmen den relativen Zeitversatz der Decks. `tempo_offset_ms` beschreibt die eingeplante Zeitverschiebung durch das veränderte Tempo. `deck_b_ms` gibt den verbleibenden Versatz an. Positive Werte bedeuten, dass Deck B später einsetzt als vorgesehen. Die Messung prüft nicht jeden Beat innerhalb der Blende. Unsichere Stellen liefern keinen Wert. Alte Messreihen bleiben unverändert.

**Zeitanzeige prüfen** · Bei laufendem Testsender im Projektordner `python teststream_clock.py` ausführen. Der stille Test liest sechs Sekunden MP3 über eine eigene Verbindung und vergleicht zwei getrennte Abschnitte mit der lokalen Titeldatei. `audio_minus_clock_ms` ist positiv, wenn der Ton der berechneten Position vorauseilt. Negative Werte bedeuten, dass der Ton hinterherläuft. Bei laufendem Mix, Tempo-Rückführung, uneindeutigem Signal oder mehr als 5 ms Differenz zwischen den Messpunkten meldet das Skript `reliable=false` und endet mit Code 1. Nach der Rückführung erneut messen. Die Messung erfasst weder Browser- und Geräteverzögerung noch den Beatversatz zwischen den Decks. Die Hörverbindung belegt vorübergehend einen Platz im Testkanal.

Der [Mixvergleich](docs/pruefung/MIXVERGLEICH-070.md) zeigt CPU, Speicher und Abweichungen vom geplanten Mixpunkt.

Für einen verdeckten Hörvergleich mit Prüftönen erzeugt `python mix_listening.py Hoerprobe` drei WAV-Paare und einen Bewertungsbogen.

**Monitoring** · Die Standardansicht umfasst 48 Stunden. Sie zählt pro bestätigtem Übergang die höchste absolute Abweichung der fünf Messpunkte vor EQ. Unvollständige Messungen erscheinen nur im Verlauf. Die Quote technischer Ersatzblenden bezieht sich auf abgeschlossene Übergänge. Sicherheitsrückfälle wegen Beatqualität zählen separat von technischen Fehlern. CPU-Zeit pro Mix und laufende Last sind verschiedene Messgrössen. Lastwerte entstehen alle fünf Sekunden und werden in Blöcken von bis zu 30 Sekunden protokolliert. Grau markiert Zeitabschnitte ohne Daten. Angezeigte Messdauer kann mehrere Testläufe umfassen.

**Qualitätsprüfung im Testsender und MP3-Test** · Der Zuschnitt zählt dekodierte Samples, damit Lücken in den MP3-Zeitstempeln die Decks nicht gegeneinander verschieben. Nach der Tempoanpassung prüft der Renderer die Bassimpulse an fünf Stellen vor dem EQ. Für einen direkten Wechsel müssen alle fünf Messungen innerhalb der Modusgrenze liegen. Bei drei oder vier verwertbaren Messungen oder bei Überschreitung der direkten Grenze ist höchstens ein weicher Wechsel möglich. Über 40 ms oder unter drei Messungen folgt die klassische Blende. Das Protokoll hält verworfene Werte unter `rejectedPhase` fest.

**Live-Vorhören** · Ein Ladekreis zeigt den Verbindungsaufbau und das Puffern an. Ein erneuter Klick bricht den Start ab. Beim Öffnen von Dashboard oder Live-Studio startet nur ein Dashboard automatisch, auch in unterschiedlichen Browsern. Mit Play lässt sich die Wiedergabe nach dem Stopp des bisherigen Players übernehmen. Bei einem abgestürzten Browser verfällt die Reservierung nach maximal 45 Sekunden. Hörerplayer, direkt geöffnete MP3-Streams und Messungen bleiben unabhängig.

**Paralleler Testsender** · Live-Studio → Testsender starten. Der lokale Kanal [musicx-test.mp3](http://127.0.0.1:18081/musicx-test.mp3) läuft unabhängig vom Icecast-Hauptsender mit einem durchgehenden 192-kbit/s-Encoder. Einstieg ca. 24 Sekunden vor dem Mix, danach eigene Uhr und dieselbe geplante Reihenfolge. Änderungen am Sendeplan können zeitversetzt erscheinen. Der Inspector hält den laufenden Mix bis zum Ende des sichtbaren Fensters. Die separate Messung von Deck B bezieht sich auf den Hauptstream. A spielt eine lineare Referenz an den gewählten Mixpunkten, B den letzten Testmitschnitt. Beide starten ungefähr vier Sekunden vor Mixbeginn. Bewertungen und technische Daten stehen im lokalen test-channel.jsonl neben rolling.json. Die Beatmessung vergleicht beide gerenderten Decks vor EQ. Bei unsicherer Analyse greift die klassische Blende. Bei fehlender Quelle oder Encoder-Ausfall endet der separate Kanal. Unter Windows startet der Worker mit reduzierter Priorität. CPU-Werte beziehen sich auf einen logischen Kern über fünf Sekunden, Speicher auf das Maximum des Prozessjobs. Der Kanal läuft auch ohne Zuhörer bis zum Stoppen oder Dashboard-Neustart.

**MP3-Test** · Unter Admin den Modus speichern und «MP3-Test vorhören» wählen. Node.js und FFmpeg berechnen einen separaten Ausschnitt aus dem Smart-Radiopuffer mit vier Sekunden Vorlauf und bei synchronisierten Übergängen acht Takten Rückführung auf das Originaltempo. «Intelligent» übernimmt die Studio-Grenzwerte. «Basswechsel bevorzugt» erlaubt den direkten Wechsel bis 30 ms bei maximal 40 ms Rasterabweichung. Lokale Bewertungen gelten nur im Studio. Bei fehlender Analyse oder Ausfall des Stereo-Renderers erzeugt FFmpeg die klassische Blende. Fehlen auch Quelldateien oder FFmpeg, entfällt die Probe. Das laufende Programm bleibt unabhängig davon.

**Auto-DJ im Pilotbetrieb** · Unter Admin «Intelligent · Basswechsel nach Beatqualität» speichern und im Live-Studio «Auto-DJ vorhören». Die Vorschau nutzt den empfohlenen Sync-Plan. Bis 20 ms zwischen den Decks und 40 ms zum Raster wechselt der Bass innert 12 ms, bis 40 und 60 ms über einen Beat. Massgeblich ist jeweils die grösste geschätzte Abweichung an fünf Messpunkten. Bei unklaren oder höheren Werten gilt die klassische Blende. Lokale Hörbewertungen können für dieselben Mixpunkte eine weichere Variante bevorzugen oder einen abgelehnten Basswechsel ausschliessen. «Klassisch überblenden» ist die Grundeinstellung. Der Live-Sender bleibt unverändert.

**Hörvorschlag im Live Studio** · Der Inspector vergleicht bis zu 16 Kombinationen und lässt zunächst den Sync-Plan ausgewählt. «Vorschlag auswählen» und «Zurück zum Sync-Plan» wechseln die Mixpunkte. Zum Anhören jeweils «Sync vorhören» drücken. Als Richtwerte für die Vorauswahl gelten maximal 20 ms zwischen den Decks und 40 ms zum eigenen Raster bei vollständigen Schätzungen. Bei vergleichbarer Genauigkeit (bis 5 ms Unterschied) bevorzugt der Inspector weniger verschobene Takte. Die musikalische Eins, Phrasen und Gesangsüberschneidungen bleiben per Gehör zu prüfen. Der Sender bleibt unverändert.

**Live vorhören** startet auf dem Dashboard und im Live Studio automatisch mit 50 % Lautstärke, sobald die Seite sichtbar und der Stream verfügbar ist. Bei blockiertem Autoplay im Miniplayer auf Play klicken. Ein laufender Stream behält beim Wechsel die Lautstärke. Nach Stopp startet er erst beim nächsten Einstieg oder auf Klick. Browser mit Web Locks lassen nur einen Dashboard-Tab gleichzeitig spielen. Die lokale Mixvorschau bleibt manuell.

**Bassphase im Mix Inspector** · Die beiden Zeilen zeigen den geschätzten Abstand der Bassimpulse zum eigenen Beatgrid an fünf Stellen der Sync-Blende. «½ ?» bedeutet, dass ein möglicher Gegenschlag mit einem anderen Impuls konkurriert. Ein Strich steht für fehlende Sicherheit. Die separate Sync-Schätzung vergleicht die beiden Decks nach der geplanten Tempoanpassung. Unter «A früher» und «B später» lassen sich ganze Takte kombinieren. «Sync vorhören» spielt die gewählte Variante lokal. «Plan» setzt die jeweilige Auswahl zurück. «Mix vorhören» bleibt beim ursprünglichen Mix oder manuellen Entwurf.

**Live Studio → Messverlauf → Fortsetzen** startet die neueste unterbrochene lokale Messreihe im MusiCX-Terminal. Der Starter prüft die Prozesssperren und die Icecast-Startzeit. Ohne gespeichertes Ziel bietet er bei weniger als zehn Messungen das Ziel zehn an. Ohne gespeicherte Quellstartzeit ist die Schaltfläche gesperrt. Manuell geladene Dateien dienen ausschliesslich der Ansicht.

**Startversatz und Beatphase** · `stream_probe.py` misst den zeitlichen Einsatz von Deck B gegenüber dem Plan. `sync_audit.py` prüft zusätzlich je Deck die Bassimpulse relativ zum lokalen Raster (`grid_a`, `grid_b`). Drei aufeinanderfolgende Messpunkte innerhalb von 8 % einer Beatdauer um den Gegenschlag lösen eine Rasterprüfung aus. Das ist ein Hinweis für den Hörvergleich. Es wird keine Korrektur ausgelöst.

**Live Studio → Messverlauf** zeigt die neueste Reihe mit Median der verwertbaren Werte. Der Fortschrittsbalken erscheint bei gespeichertem Messziel. «Messreihe laden» öffnet ältere JSONL-Dateien lokal. «Aktuelle Reihe» aktiviert die automatische Aktualisierung wieder. «Im Inspector öffnen» rekonstruiert einen Übergang aus lokalen MP3s und gespeicherten Mixpunkten. Die Messreihe enthält keinen Tonmitschnitt. «Zurück zu Live» löst das Titelpaar. In der Sync-Hörprobe folgen Basswechsel und Tauschblende den lokalen Taktzeiten von Deck A.

**Live-Studio → Messverlauf** · Die Mitte markiert den geplanten Einsatz von Deck B. Links beginnt B früher, rechts später. Die Skala endet bei ±60 ms, der Zahlenwert bleibt vollständig sichtbar. Unsichere Werte zählen weder für Median noch für maximale Abweichung. Die Kennzahlen beziehen sich auch bei gefilterter Liste auf die ganze Reihe. Die Anzeige misst den Start, die Sync-Vorschau schätzt die Beatphase.

**Blendenarten vergleichen** · Im Messverlauf eine Blendenart wählen und bei Bedarf den Filter für auffällige oder unsichere Messungen zuschalten. Die Schaltflächen zeigen verwertbare Messungen, Gesamtzahl und den Median der absoluten Abweichung. Frühe und späte Einsätze zählen gleich. Der Median in der Kopfzeile behält das Vorzeichen. «Alle» hebt die Auswahl der Blendenart auf.

**Messung vorhören** · «Im Inspector öffnen» lädt das gemessene Titelpaar. «Mix vorhören» rekonstruiert die Blende lokal aus den Mixpunkten und der gespeicherten Blendenart. Ohne Modus wird eine klassische Blende verwendet. Neue adaptive Messungen enthalten Basspunkt, Taktzeiten beider Decks und die Tempo-Rückführung. Der automatische Verlauf kann diese Angaben auch aus dem letzten MiB des lokalen Senderprotokolls ergänzen, wenn Plan-ID, Titel, Blendenart und Mixpunkte exakt passen. Importierte Dateien verwenden nur ihre eigenen Daten. Ohne vollständige Zeitdaten ist der Basswechsel eine Näherung. Eigene Mixpunkte deaktivieren den aufgezeichneten Tempoverlauf. «Messung wiederherstellen» setzt die Vorschau zurück und erhält eigene Entwürfe. «Auto-DJ vorhören» berechnet eine eigene Variante.

**Beatphase vor EQ** · Bei Basswechseln die Detailzeile aufklappen. Die fünf Werte schätzen den zeitlichen Abstand der Bassimpulse von B zu A nach der Tempoanpassung vor dem Equalizer. Die BPM-Angaben zeigen die ursprünglichen Tempi. Der Auffälligkeitsfilter berücksichtigt auch unklare Phasenwerte und Abweichungen über 20 ms. Klassische Blenden erhalten keine Werte aus verworfenen Varianten. Die Startstatistik bleibt separat.

**Hörbewertung mit Messwerten** · Im Inspector «Mix vorhören» starten und bis zum Basswechsel oder zur Mitte der klassischen Blende hören. Bei unveränderter Vorschau mit Plan-ID erscheint «verknüpft». Daumen wählen, bei Bedarf Gründe markieren und «Im Studio speichern» drücken. Das Studio speichert eine Meinung je Plan-ID. Entwürfe und neu berechnete Varianten bleiben getrennt. Die letzten 20 verknüpften Bewertungen erscheinen unter «Hörbewertungen im Studio». «Nachhören» kennzeichnet negative Bewertungen bei höchstens 20 ms absolutem Startversatz und fünf vollständigen Phasenwerten innerhalb ±20 ms ohne angenäherten Tempoverlauf.

**Status der Beatmessung** · Bis zum ersten Messwert zeigt der Monitor «Warte auf ersten Titelwechsel». Dashboard und CMD erkennen eine aktive Messung über eine gemeinsame Sperre im Messordner. Nach einem Update zuerst die laufende Messreihe abschliessen lassen. Ältere Prozesse verwenden die gemeinsame Sperre noch nicht.

**Unterbrochene Beatmessung fortsetzen** mit `python stream_probe.py --count 10 --resume mix-probe-123.jsonl`. Den Beispielnamen durch den Protokollnamen im lokalen Messordner ersetzen. Die Anzahl ist das Gesamtziel. Der Prüfer übernimmt die bisherigen Zeilen in eine neue Datei und vermerkt die Fortsetzung bei der ersten neuen Messung. Bei einem Quellenwechsel bricht er ab. Für alte Protokolle ohne `source` den damaligen Icecast-Start im unabhängigen Monitoring prüfen und mit `--legacy-source` angeben. Fehlt der Nachweis, eine neue Serie starten. Zeitliche Lücken zwischen den Reihen bleiben bestehen.

**Sync-Schätzung im Mix Inspector** · Vor dem Vorhören prüft das Studio wiederkehrende Bassimpulse in beiden Tracks mit der geplanten Tempoanpassung. Orange markiert Stellen über 60 ms oder eine unsichere Schätzung. Der Test kann Abweichungen übersehen und erkennt keine Verschiebung um ganze Beats. Die musikalische Eins bitte separat prüfen. Im Offline-Bericht steht die Schätzung unter `forecast_ms`, die Messung am gerenderten Signal unter `sync_profile_ms`.

**Dauertest und Sync-Prüfung** · `live_check.py` nennt bei fehlenden Messungen den Grund. Alte Lücken bleiben ungeklärt (`unknown`). `python sync_audit.py --per-direction 12` prüft offline bis zu 24 Übergänge. `sync_profile_ms` zeigt die Beatabweichung bei 0, 25, 50, 75 und 100 Prozent der Sync-Blende. `edges_only` bedeutet über 60 ms nur an den äusseren Messpunkten, `interior` auch oder ausschliesslich innen. `uncertain` markiert fehlende Punkte. Der Vorher-Nachher-Vergleich nutzt weiterhin Anfang, Mitte und Ende.

**Hörvergleich im Studio** mit «Paar festhalten». «Mix vorhören» und «Sync vorhören» starten die jeweilige Fassung von vorne. Ein zweiter Klick auf dieselbe Taste stoppt die Vorschau. «Zurück zu Live» oder ein Menüwechsel löst die Fixierung. Der Sender läuft weiter.

**MP3 vor dem Upload prüfen** mit `python mp3_check.py datei.mp3`. Pro Datei erscheint eine JSON-Zeile mit fehlenden oder unlesbaren Angaben. Der Test liest nur die MP3. `confirmed_downbeat` nennt den Abstand der bestätigten Eins vom ersten Beat in Schlägen (0 bis 3). `null` bedeutet, dass keine nutzbare Bestätigung vorliegt. Siehe [ID3-Format und Prüfbeispiele](docs/pruefung/ABNAHME-050.md#takt-eins-in-der-mp3). Exitcode 0 bestätigt nur den Lesevorgang.

**Eins auf A und B** lässt sich für die Sync-Hörprobe getrennt wählen. Die Automatik vergleicht Akzente in zwei Abschnitten von je 16 Takten. Bei unklarer Eins bleibt die Hörprobe auf dem Raster. Eigene Mixpunkte haben Vorrang. `python bar_plan.py --accents` benötigt FFmpeg und Node.js und erzeugt `accent-plan-preview.json` mit einer separaten Momentaufnahme. Nur beidseitig geschätzte Taktpositionen kommen als Vorschlag infrage. Bei einer zwischenzeitlichen Änderung der Rotation erscheint `snapshot_outdated`. Keine Übernahme in den Sender.

**Taktpositionen im Sendepuffer prüfen** mit `python bar_plan.py`. Fehlende Audioanalysen werden im Arbeitsspeicher ergänzt. Die Datei `bar-plan-preview.json` neben `rolling.json` ist eine Momentaufnahme mit vorgeschlagenen 4/4-Mixpunkten und Tempoverhältnissen. `old_adaptive_offsets` zählt den relativen Abstand der bisherigen Einstiege in Schlägen modulo vier. Auch bei null Abstand können beide Decks auf dem falschen Schlag starten. Die Referenz ist der erste Rasterbeat. Die musikalische Eins muss separat geprüft werden. Die Datei wird vom Sender nicht eingelesen.

**Pegel prüfen** · Bei sicheren Alternativen bevorzugt der Auto-DJ einen nahe gelegenen Mixpunkt mit geringerem Pegelunterschied. [Messung und Grenzen](docs/TESTSTREAM.md#pegel-bei-der-mixpunktwahl).

**Sync offline prüfen** mit `python sync_audit.py --per-direction 4` im Projektordner. Benötigt lokal Node.js, FFmpeg und einen analysierten Smart-Puffer. `--skip-per-direction 4` überspringt je Richtung vier geeignete Paare. Verglichen werden bisherige Mixpunkte und Studio-Vorschlag inklusive Tempoanpassung von B. Die Analyse misst Bassimpulse am Anfang, in der Mitte und am Ende der Blende. `check_grid` markiert im bisherigen Plan über 60 ms, `check_sync` einen grösseren Maximalversatz nach Sync, `uncertain` fehlende Messungen und `listen` Kandidaten zum Gegenhören. Keine Titel, Audiodateien oder Änderungen am Sendeplan im Bericht. Keine Prüfung der musikalischen Eins oder der Icecast-Latenz.

**Vorhören** beginnt bei jedem neuen Start mit 50 % am MusiCX-Regler. Die Lautstärke im gesendeten Stream bleibt unverändert.

**Mix Inspector** verwendet für Vorschau und Sync-Vorschau die lokale Audiozeit. Normalansicht mit je acht Sekunden Vor- und Nachlauf, Zoom mit 1,5 Sekunden, bei Sync inklusive der Rückführung. Während der Hörprobe bleibt der Zoom fest. Die ungefähre Live-Position berücksichtigt nach Möglichkeit den Playerpuffer. Das nächste Paar erscheint nach dem sichtbaren Nachlauf.

**Live Studio → Sync vorhören** richtet Deck B im 4/4-Raster an A aus. Falls nötig unter «Eins auf B» korrigieren. Bei eigenen Mixpunkten gelten beide Einsätze als Taktanfang. Lokale Drift wird bei ausreichenden Bassimpulsen taktweise berücksichtigt, sonst gilt das konstante Raster. Bis 12 % Tempoanpassung, danach Rückkehr über rund acht Takte. Nur Studio, keine Änderung am Sender.

**Übergangsmessung** mit python stream_probe.py --count 10 protokolliert die verwendeten Zeitpunkte in Sekunden relativ zum jeweiligen Mixstart und bei unzuverlässigen Ergebnissen einen Grund. Die Messung prüft die zeitliche Platzierung, keine musikalische Beatphase.

**Admin → Lokale Dienste** startet Dashboard oder Player einzeln neu. Der separate Windows-Watchdog prüft HTTP und versucht je Dienst bis zu drei automatische Starts in fünf Minuten, bei Terminalproblemen auch im Hintergrund. Bei Fehlern %LOCALAPPDATA%\\MusiCX\\pilot\\watchdog.log prüfen. Stop-MusiCX.cmd beendet die Überwachung vor den Diensten. Nur lokal verwenden.

**Lokale Dienste** · Fehlen die Systemdaten, öffnet «Dashboard-Neustart prüfen» die Verwaltung. Dort kannst du den Neustart eines überwachten Dienstes bestätigen. Ein aktiver Testsender oder eine lokal registrierte adaptive Engine sperrt den Dashboard-Neustart. Ältere Dienste ohne diese Prüfung nur in einer Sendepause aktualisieren. Bei einer fehlenden Netzwerkquelle die Auswahl vor dem Speichern prüfen.

**Geplante Admin-Bereiche** · Sender (Name und Sendeprofil), Auto-DJ (Übergänge und Ersatzrotation), Medien (Import und Speicher), Player (Darstellung) und Betrieb (Überwachung und Sicherung). Neue Einstellungen sollen vor dem Speichern geprüft werden und nach dem Neustart erhalten bleiben.

**Systeminformationen** im Monitoring zeigen Betriebssystem, Architektur und logische Prozessoren. Die Zahl der physischen Kerne erscheint nur bei vollständigen Angaben. Bei RAM und Anwendungslaufwerk siehst du die belegte, gesamte und verfügbare Kapazität. Für das Laufwerk zählt der vom System gemeldete freie Platz. Bei älteren Messwerten fehlt diese Angabe. Die Containerwerte umfassen nur die beschreibbare Schicht. Medien, Audiopuffer und Anwendungsdateien stehen separat. Restart-Dashboard.cmd aktualisiert nur das verwaltete Dashboard.

**[Admin](http://127.0.0.1:18081/#admin)** · Monatslimit, Zählrichtung und Netzwerkquelle einstellen. Das Monitoring zeigt Restvolumen, Gesamtsummen und die Systemausstattung. [Messgrenzen und Ausbauplan](docs/plan/ADMIN.md).

**Navigation** · Das [Dashboard](http://127.0.0.1:18081/#dashboard) zeigt Now Playing, Ausgangspegel und nächste Titel. Der Miniplayer bleibt beim Scrollen sichtbar. Ein Klick auf Cover oder Titel führt zurück zum Dashboard. Beide Player steuern dieselbe lokale Wiedergabe. Das [Live Studio](http://127.0.0.1:18081/#studio) zeigt den Mix Inspector, [Streaming](http://127.0.0.1:18081/#stream) die Verbindungen, den Puffer und den Systemstatus.

**Erneuter Start** · `Start-MusiCX.cmd` verwendet das bestehende Windows-Terminal-Fenster MusiCX. Ein erreichbarer Smart-Stream bleibt aktiv. Laufende Messungen mit Prozesssperre bleiben erhalten. Fehlende Prozesse starten neu, auch eine bereits abgeschlossene Messreihe. Für bereits laufende Webdienste ohne eigenen Tab öffnen sich reine Statusanzeigen. `Status-MusiCX.cmd` ergänzt nur die Anzeigen 02 und 03. Das Schliessen einer Statusanzeige lässt den Dienst weiterlaufen.

**Signalprüfung im Windows-Piloten** · Starte bei laufendem Sender optional `python signal_watch.py` mit dem FFmpeg des Piloten. Bei Bedarf den Pfad über `MUSICX_FFMPEG` setzen. Beende die Prüfung mit Strg+C. Sie öffnet eine eigene lokale Prüfverbindung zu Port 18000 und dekodiert kurze Abschnitte im Speicher. Es wird kein Audio gespeichert. Zehn Sekunden unter rund −50 dBFS lösen eine Warnung aus. Längerer Verbindungsverlust und nicht lesbares Audio werden getrennt gemeldet. Die Prüfung startet keine Dienste neu.

**Hörerstatistik** · Das Monitoring unterscheidet Verbindungen über den lokalen Player von internen Prüfungen (Dashboard-Vorhören, Player-Abgleich, Übergangs- und Signalprüfung). Beide Prozesse benötigen dieselbe lokale Monitoring-Datenbank. Angezeigt werden der letzte Messwert, Durchschnitt und Spitze der erfassten Stichproben. Kurze Verbindungen können zwischen zwei Messpunkten liegen. Direkte Icecast-Zugriffe sind nur in der Gesamtsumme enthalten. Die Titelhistorie beruht auf gemeldeten Metadaten. Sie kann kurze Titelwechsel oder Wiederholungen mit identischen Angaben übersehen.

**Windows-Pilot** · `Start-MusiCX.cmd` oder `./Start-MusiCX.ps1` öffnet CMD-Tabs für Sender, Dashboard, Player, 48-Stunden-Test und zehn Übergangsmessungen im Windows-Terminal-Fenster MusiCX. Ohne Windows Terminal starten einzelne CMD-Fenster. Der Starter öffnet Docker Desktop bei Bedarf und das Dashboard im Standardbrowser. Er benötigt Python im PATH, die Docker-Linux-Engine und einen importierten Katalog. Laufende Dienste werden wiederverwendet. Messungen aus Versionen vor #90 erkennt der Starter unter Umständen nicht. `Stop-MusiCX.cmd` oder `./Stop-MusiCX.ps1` beendet die verwalteten Dienste. Die Ergebnisse abgeschlossener Messungen bleiben im Tab sichtbar. Für den bisherigen Hintergrundbetrieb ohne Messungen steht weiterhin `python musicx_launcher.py start` zur Verfügung.

**[Monitoring](http://127.0.0.1:18081/#system)** · Das Dashboard erfasst alle 30 Sekunden Streams und Hostwerte und hält sieben Tage in der lokalen SQLite-Datenbank neben dem Katalog vor. Die Verlaufsliste zeigt bis zu 100 beobachtete Abschnitte und Titelwechsel. Prüfverbindungen zählen mit. Die CPU- und RAM-Werte stammen vom Rechner des Dashboard-Prozesses. Docker-Zugriff ermöglicht Messungen an den Icecast-Netzwerkschnittstellen inklusive Protokollverkehr sowie die Grösse der beschreibbaren Container-Schichten. Die Speicherübersicht wird alle fünf Minuten aktualisiert. Auf dem Dashboard blendet «Werte» die Stereo-Pegelzahlen ein.

Die schematische Karte gruppiert aktive Player-Verbindungen lokal. Direkte Icecast-Zugriffe sind nicht kartiert. Optional verweist `MUSICX_GEO_CSV` beim Player auf eine lokale UTF-8-Datei mit den Spalten `CIDR,Ort,Breitengrad,Längengrad` ohne Kopfzeile. Der erste Treffer zählt. Private Adressen erhalten keinen Standort. `MUSICX_TRUSTED_PROXY` nur setzen, wenn ausschliesslich der bezeichnete Proxy den Player erreichen kann und er `X-Real-IP` immer überschreibt. Im lokalen Pilotbetrieb bleibt die Variable leer.

Dieser Teil von MusiCX soll auch dann Radio ausstrahlen, wenn die Programmplanung vorübergehend ausfällt. Dafür hält der Server Musik, freigegebene Beiträge und einen rollierenden Sendeplan lokal bereit.

**Konzeptstand v0.1 · 21.12.2026**  
Die Dokumente beschreiben den geplanten Betrieb. Der [interne Teststream](docs/TESTSTREAM.md) läuft als lokaler Pilot mit synthetischem Audio. Der [isolierte Core-Test](docs/BETRIEB.md) prüft Revisionen und simuliert den Ersatzbetrieb, der laufende Sender bleibt davon getrennt. Der adaptive Auto-DJ nutzt optional [Gesangsmarken](docs/MUSIKBIBLIOTHEK.md#gesang-im-mixfenster) und zeigt Zeit-Hinweise aus synchronisierten Lyrics.

[Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/) · [Repository-Einstellungen](https://markuskeller8200.github.io/markussxch-musicx-streaming/einstellungen.html)

[Portal vor dem Update prüfen](tests/test_portal_backup.py) · Der Wiederherstellungstest prüft Version und Datenbankschema vor dem Update. Nach einer inkompatiblen Änderung an einer Testkopie funktionieren Anmeldung und Planung mit der ursprünglichen Version wieder. [#203](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/203)

Der isolierte Sendertest prüft die Rückkehr zum bisherigen Container nach einem MP3-Decodierfehler. Zwei Testhörer messen Datenlücken und Stille. [#203](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/203)

## Einstieg

[DJ-Set starten, Ansagen vorhören und Musikabsenkung speichern](Jingles/README.md)

**Live Studio → Moderation** · Gib den Namen der Sendung ein und wähle eine lokale Systemstimme. Die Zuordnung wird gespeichert. «Stimme vorhören» spielt einen Beispielsatz. Für einen Beitrag wählst du die Art, prüfst die Vorschau und gibst die Probe frei. Die Ausgabe ist nur auf deinem Gerät hörbar. Bei fehlenden Stimmen bleibt die Probe aus. [#54](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/54)

- **Wetter** · Gib Ort, Datenstand in Gerätezeit und Text ein. Nach zwei Stunden verfällt die Meldung. [#55](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/55)
- **Nachrichten** · Prüfe die Quelle selbst, trage die HTTPS-Adresse und die Meldung ein und bestätige die Quelle. Kein automatischer Abruf. Nach sechs Stunden verfällt die Meldung. [#56](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/56)
- **Uhrzeit** · Wähle Zeitzone und Verzögerung. Die Zeit wird zum Start berechnet. Bleibe im Tab. Bei mehr als zwei Sekunden Verspätung entfällt die Probe. [#57](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/57)

**Warteschlange → Musikredaktion** · Wähle Thema und optional einen Tempobereich als Annäherung an die Stimmung. Ohne Vorgabe sind Titel ohne BPM möglich. Prüfe die Reihenfolge und verschiebe oder entferne Titel. Die Übernahme ersetzt nur den bearbeitbaren Teil nach den vier festen Titeln. Für denselben Interpreten müssen drei andere Titel dazwischenliegen. Die Prüfung bezieht sich auf den sichtbaren Entwurf. [#58](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/58), [#60](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/60)

**Live Studio → Hörbewertungen im Studio** · Ein lokaler Nächste-Nachbarn-Vergleich nutzt bis zu fünf ähnliche Hörurteile aus der angezeigten Historie mit gleichem Bassmodus. Grundlage sind Startversatz, mittlerer und maximaler absoluter Phasenversatz. Die betrachtete Messnummer bleibt ausgeschlossen. Bei weniger als drei Vergleichsfällen, weniger als 75 % Zustimmung oder unvollständigen Daten bleibt die Prognose unsicher. [#59](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/59)

**Live Studio → Titelansage** · [#52](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/52), [#53](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/53) · Ein lokales Textmuster verwendet Titel und Interpret des nächsten Stücks. Ändere den Text, prüfe «Vorschau» und wähle «Text freigeben». Über «Text speichern» erhältst du eine Textdatei. Die Freigabe gilt nur im aktuellen Tab und verfällt bei einer Änderung des Texts, des Titelpaars oder des Zeitfensters. Es wird keine Sprache erzeugt oder gesendet.

Die Zeit beginnt nach der Blende und endet eine Sekunde vor der ersten Gesangsmarke. Die Sprechzeit ist eine Schätzung. Fehlen Titel, Interpret, Übergang oder Gesangsmarken, bleibt die Freigabe gesperrt. Die Musik läuft unverändert weiter.

**Live Studio** · Starte den Haupt- oder Teststream. Wähle unter «Jingles vorhören» ein Paar und starte eine der beiden Ansagen. Stelle die Absenkung zwischen 0 und 30 dB ein. «Stopp» beendet nur die Ansage. «Ordner wählen» liest lokale Paare aus intro.wav und outro.wav direkt im Browser. Die Hörprobe ändert weder den Sender noch den gespeicherten Standard. [#270](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/270)

**Lokaler Pilot** · [Spontane DJ-Session mit Mixxx, VirtualDJ oder einer freigegebenen URL](docs/pruefung/DJ-SESSION-080.md). Das optionale Modul benötigt das HTTPS-Portal. Fremdstreams müssen TLS 1.2 oder neuer unterstützen. Der automatische Test prüft beide Ansagen mit Testsignalen über eine durchgehende HTTPS-Verbindung. Prüfe vor dem Einsatz den Wechsel und die Rückkehr am gleichen Hörerstream. [Geplante Fremdstreams separat einschalten](docs/pruefung/DJ-SESSION-080.md#geplante-fremdstreams).

Das linke Menü passt die Zeilenhöhe an das Fenster an. Bei wenig Platz kannst du in der Liste scrollen. Hilfe und Version bleiben darunter erreichbar.

[Hörerseite und iFrame](docs/PLAYER.md) mit kompakter Zeitanzeige unter der Steuerung über `python player.py` auf Port 18082 starten.

Für das laufend ergänzte Programm zuerst den lokalen Musikkatalog erstellen, dann `python pilot.py radio` und `python dashboard.py` starten.

[Auto-DJ, Outro-Cues, Mix-Countdown, Messreihen und Pufferprüfung](docs/AUTO-DJ.md)

[Lokale Musikbibliothek](docs/MUSIKBIBLIOTHEK.md) mit Drag-and-drop, stoppbarer ID3-Sammelprüfung, lokaler Audioanalyse und Schätzungen für Takt-Eins und Phrasen von 8, 16 und 32 Takten für den Auto-DJ, Qualitätsfiltern, CSV-Korrekturliste für TagStudio und Vorhören. Nach einer abgelehnten Datei kann die nächste Prüfung unmittelbar beginnen. Die Phrasenschätzung verlangt wiederkehrende Abschnittswechsel in beiden Titelhälften. Uploads bis 64 MiB pro MP3 bleiben separat im Importordner und werden nicht automatisch gesendet.

Für das [MusiCX-Dashboard](http://127.0.0.1:18081/) nach dem Start des Streams in einem zweiten Terminal `python dashboard.py` ausführen. [Anleitung](docs/TESTSTREAM.md#lokales-dashboard). Im [Live Studio](http://127.0.0.1:18081/#studio) zeigt der Mix Inspector beide Wellenformen und spielt den geplanten Übergang auf Wunsch lokal ab. Unter «Mix anpassen» kannst du eine eigene Variante pro Titelpaar speichern und mit dem Auto-DJ vergleichen. Der [Mix Inspector](docs/AUTO-DJ.md#live-studio) bietet fünf Übergänge und eine separate Basssteuerung zum lokalen Vorhören. «Warum diese Blende?» zeigt Timing, Tempo und Mixpunkte. Hörbewertungen lassen sich je Variante im lokalen Studio zusammenfassen. In der [Warteschlange](http://127.0.0.1:18081/#queue) kannst du die Reihenfolge lokal entwerfen und Übergänge vorhören. Für Radio und Smart kannst du den Entwurf [nach Bestätigung in den Sendepuffer übernehmen](docs/AUTO-DJ.md#reihenfolge-für-den-sender-übernehmen). Der [Sendeplan](http://127.0.0.1:18081/#plan) zeigt denselben Entwurf auf zwei Decks. Der [Wochenplan](http://127.0.0.1:18081/#week) verwaltet wiederkehrende Sendefenster und DJ-Sets im Browser. Im [Set-Editor](http://127.0.0.1:18081/#sets) kannst du [M3U und M3U8 mit Mixmarken](docs/AUTO-DJ.md#dj-sets) importieren, Titel zuordnen, Mixmarken verschieben, Übergänge als Presets speichern und das ganze Set vorhören.

Mit Docker Compose und Python 3 startet `python pilot.py up` den [lokalen Teststream](http://127.0.0.1:18000/musicx.mp3). Vor dem Abhören die Lautstärke reduzieren. `python pilot.py down` beendet ihn.

- [Streamingkonzept und Speicherbudget](docs/KONZEPT.md)
- [Betrieb, Störungen und Abnahmetests](docs/BETRIEB.md)
- [Gemeinsame Schnittstelle](docs/SCHNITTSTELLEN.md)
- [Beispielplan für den Integrationstest](examples/sendeplan.json)

[Core](docs/CORE.md) plant das Programm. Der Streamingserver prüft, aktiviert und protokolliert die Ausspielung. Originale werden in [TagStudioSX](https://github.com/MarkusKeller8200/markussxch-tagstudio) gepflegt. Musik, Backups und Zugangsdaten gehören nicht ins Repository.

### Mobiler Player und Einbettung

Die Einbettung lässt sich in voller Breite, mit 375 und mit 320 Pixeln prüfen. Nach Netzverlust verbindet sich der Player wieder, wenn die Wiedergabe zuvor aktiv war. Unterstützte Geräte zeigen Titel und Interpret am Sperrbildschirm. [#63](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/63), [#64](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/64)

Im Pilotbetrieb auf dem Telefon «Live hören» antippen, Bildschirm sperren und pausieren. Danach erneut starten und zwischen WLAN und Mobilfunk wechseln, sofern der Pilot über beide Netze erreichbar ist. Bei Fehlern folgen maximal drei Versuche nach 10, 20 und 40 Sekunden. Ein manueller Stopp beendet alle Versuche. Gerätetest und öffentliche Freigabe stehen aus.
