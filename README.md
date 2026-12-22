# MusiCX Streaming

**MP3-Test** · Unter Admin den Modus speichern und «MP3-Test vorhören» wählen. Node.js und FFmpeg berechnen einen separaten Ausschnitt aus dem Smart-Radiopuffer mit vier Sekunden Vorlauf und bei synchronisierten Übergängen acht Takten Rückführung auf das Originaltempo. «Intelligent» übernimmt die Studio-Grenzwerte. «Basswechsel bevorzugt» erlaubt den direkten Wechsel bis 30 ms bei maximal 40 ms Rasterabweichung. Lokale Bewertungen gelten nur im Studio. Bei fehlender Analyse oder Ausfall des Stereo-Renderers erzeugt FFmpeg die klassische Blende. Fehlen auch Quelldateien oder FFmpeg, entfällt die Probe. Das laufende Programm bleibt unabhängig davon.

**Auto-DJ im Pilotbetrieb** · Unter Admin «Intelligent · Basswechsel nach Beatqualität» speichern und im Live-Studio «Auto-DJ vorhören». Die Vorschau nutzt den empfohlenen Sync-Plan. Bis 20 ms zwischen den Decks und 40 ms zum Raster wechselt der Bass innert 12 ms, bis 40 und 60 ms über einen Beat. Massgeblich ist jeweils die grösste geschätzte Abweichung an fünf Messpunkten. Bei unklaren oder höheren Werten gilt die klassische Blende. Lokale Hörbewertungen können für dieselben Mixpunkte eine weichere Variante bevorzugen oder einen abgelehnten Basswechsel ausschliessen. «Klassisch überblenden» ist die Grundeinstellung. Der Live-Sender bleibt unverändert.

**Hörvorschlag im Live Studio** · Der Inspector vergleicht bis zu 16 Kombinationen und lässt zunächst den Sync-Plan ausgewählt. «Vorschlag auswählen» und «Zurück zum Sync-Plan» wechseln die Mixpunkte. Zum Anhören jeweils «Sync vorhören» drücken. Als Richtwerte für die Vorauswahl gelten maximal 20 ms zwischen den Decks und 40 ms zum eigenen Raster bei vollständigen Schätzungen. Bei vergleichbarer Genauigkeit (bis 5 ms Unterschied) bevorzugt der Inspector weniger verschobene Takte. Die musikalische Eins, Phrasen und Gesangsüberschneidungen bleiben per Gehör zu prüfen. Der Sender bleibt unverändert.

**Live vorhören** startet auf dem Dashboard und im Live Studio automatisch mit 50 % Lautstärke, sobald die Seite sichtbar und der Stream verfügbar ist. Bei blockiertem Autoplay im Miniplayer auf Play klicken. Ein laufender Stream behält beim Wechsel die Lautstärke. Nach Stopp startet er erst beim nächsten Einstieg oder auf Klick. Browser mit Web Locks lassen nur einen Dashboard-Tab gleichzeitig spielen. Die lokale Mixvorschau bleibt manuell.

**Bassphase im Mix Inspector** · Die beiden Zeilen zeigen den geschätzten Abstand der Bassimpulse zum eigenen Beatgrid an fünf Stellen der Sync-Blende. «½ ?» bedeutet, dass ein möglicher Gegenschlag mit einem anderen Impuls konkurriert. Ein Strich steht für fehlende Sicherheit. Die separate Sync-Schätzung vergleicht die beiden Decks nach der geplanten Tempoanpassung. Unter «A früher» und «B später» lassen sich ganze Takte kombinieren. «Sync vorhören» spielt die gewählte Variante lokal. «Plan» setzt die jeweilige Auswahl zurück. «Mix vorhören» bleibt beim ursprünglichen Mix oder manuellen Entwurf.

**Live Studio → Messverlauf → Fortsetzen** startet die neueste unterbrochene lokale Messreihe im MusiCX-Terminal. Der Starter prüft die Prozesssperren und die Icecast-Startzeit. Ohne gespeichertes Ziel bietet er bei weniger als zehn Messungen das Ziel zehn an. Ohne gespeicherte Quellstartzeit ist die Schaltfläche gesperrt. Manuell geladene Dateien dienen ausschliesslich der Ansicht.

**Startversatz und Beatphase** · `stream_probe.py` misst den zeitlichen Einsatz von Deck B gegenüber dem Plan. `sync_audit.py` prüft zusätzlich je Deck die Bassimpulse relativ zum lokalen Raster (`grid_a`, `grid_b`). Drei aufeinanderfolgende Messpunkte innerhalb von 8 % einer Beatdauer um den Gegenschlag lösen eine Rasterprüfung aus. Das ist ein Hinweis für den Hörvergleich. Es wird keine Korrektur ausgelöst.

**Live Studio → Messverlauf** zeigt die neueste Reihe mit Median der verwertbaren Werte. Der Fortschrittsbalken erscheint bei gespeichertem Messziel. «Messreihe laden» öffnet ältere JSONL-Dateien lokal. «Aktuelle Reihe» aktiviert die automatische Aktualisierung wieder. «Im Inspector öffnen» rekonstruiert einen Übergang aus lokalen MP3s und gespeicherten Mixpunkten. Die Messreihe enthält keinen Tonmitschnitt. «Zurück zu Live» löst das Titelpaar. In der Sync-Hörprobe folgen Basswechsel und Tauschblende den lokalen Taktzeiten von Deck A.

**Unterbrochene Beatmessung fortsetzen** mit `python stream_probe.py --count 10 --resume mix-probe-123.jsonl`. Den Beispielnamen durch den Protokollnamen im lokalen Messordner ersetzen. Die Anzahl ist das Gesamtziel. Der Prüfer übernimmt die bisherigen Zeilen in eine neue Datei und vermerkt die Fortsetzung bei der ersten neuen Messung. Bei einem Quellenwechsel bricht er ab. Für alte Protokolle ohne `source` den damaligen Icecast-Start im unabhängigen Monitoring prüfen und mit `--legacy-source` angeben. Fehlt der Nachweis, eine neue Serie starten. Zeitliche Lücken zwischen den Reihen bleiben bestehen.

**Sync-Schätzung im Mix Inspector** · Vor dem Vorhören prüft das Studio wiederkehrende Bassimpulse in beiden Tracks mit der geplanten Tempoanpassung. Orange markiert Stellen über 60 ms oder eine unsichere Schätzung. Der Test kann Abweichungen übersehen und erkennt keine Verschiebung um ganze Beats. Die musikalische Eins bitte separat prüfen. Im Offline-Bericht steht die Schätzung unter `forecast_ms`, die Messung am gerenderten Signal unter `sync_profile_ms`.

**Dauertest und Sync-Prüfung** · `live_check.py` nennt bei fehlenden Messungen den Grund. Alte Lücken bleiben ungeklärt (`unknown`). `python sync_audit.py --per-direction 12` prüft offline bis zu 24 Übergänge. `sync_profile_ms` zeigt die Beatabweichung bei 0, 25, 50, 75 und 100 Prozent der Sync-Blende. `edges_only` bedeutet über 60 ms nur an den äusseren Messpunkten, `interior` auch oder ausschliesslich innen. `uncertain` markiert fehlende Punkte. Der Vorher-Nachher-Vergleich nutzt weiterhin Anfang, Mitte und Ende.

**Hörvergleich im Studio** mit «Paar festhalten». «Mix vorhören» und «Sync vorhören» starten die jeweilige Fassung von vorne. Ein zweiter Klick auf dieselbe Taste stoppt die Vorschau. «Zurück zu Live» oder ein Menüwechsel löst die Fixierung. Der Sender läuft weiter.

**MP3 vor dem Upload prüfen** mit `python mp3_check.py datei.mp3`. Pro Datei erscheint eine JSON-Zeile mit fehlenden oder unlesbaren Angaben. Der Test liest nur die MP3. `unsupported` bedeutet, dass die bestätigte Eins noch kein unterstütztes Austauschformat hat. Exitcode 0 bestätigt nur den Lesevorgang.

**Eins auf A und B** lässt sich für die Sync-Hörprobe getrennt wählen. Die Automatik vergleicht Akzente in zwei Abschnitten von je 16 Takten. Bei unklarer Eins bleibt die Hörprobe auf dem Raster. Eigene Mixpunkte haben Vorrang. `python bar_plan.py --accents` benötigt FFmpeg und Node.js und erzeugt `accent-plan-preview.json` mit einer separaten Momentaufnahme. Nur beidseitig geschätzte Taktpositionen kommen als Vorschlag infrage. Bei einer zwischenzeitlichen Änderung der Rotation erscheint `snapshot_outdated`. Keine Übernahme in den Sender.

**Taktpositionen im Sendepuffer prüfen** mit `python bar_plan.py`. Fehlende Audioanalysen werden im Arbeitsspeicher ergänzt. Die Datei `bar-plan-preview.json` neben `rolling.json` ist eine Momentaufnahme mit vorgeschlagenen 4/4-Mixpunkten und Tempoverhältnissen. `old_adaptive_offsets` zählt den relativen Abstand der bisherigen Einstiege in Schlägen modulo vier. Auch bei null Abstand können beide Decks auf dem falschen Schlag starten. Die Referenz ist der erste Rasterbeat. Die musikalische Eins muss separat geprüft werden. Die Datei wird vom Sender nicht eingelesen.

**Sync offline prüfen** mit `python sync_audit.py --per-direction 4` im Projektordner. Benötigt lokal Node.js, FFmpeg und einen analysierten Smart-Puffer. `--skip-per-direction 4` überspringt je Richtung vier geeignete Paare. Verglichen werden bisherige Mixpunkte und Studio-Vorschlag inklusive Tempoanpassung von B. Die Analyse misst Bassimpulse am Anfang, in der Mitte und am Ende der Blende. `check_grid` markiert im bisherigen Plan über 60 ms, `check_sync` einen grösseren Maximalversatz nach Sync, `uncertain` fehlende Messungen und `listen` Kandidaten zum Gegenhören. Keine Titel, Audiodateien oder Änderungen am Sendeplan im Bericht. Keine Prüfung der musikalischen Eins oder der Icecast-Latenz.

**Vorhören** beginnt bei jedem neuen Start mit 50 % am MusiCX-Regler. Die Lautstärke im gesendeten Stream bleibt unverändert.

**Mix Inspector** verwendet für Vorschau und Sync-Vorschau die lokale Audiozeit. Normalansicht mit je acht Sekunden Vor- und Nachlauf, Zoom mit 1,5 Sekunden, bei Sync inklusive der Rückführung. Während der Hörprobe bleibt der Zoom fest. Die ungefähre Live-Position berücksichtigt nach Möglichkeit den Playerpuffer. Das nächste Paar erscheint nach dem sichtbaren Nachlauf.

**Live Studio → Sync vorhören** richtet Deck B im 4/4-Raster an A aus. Falls nötig unter «Eins auf B» korrigieren. Bei eigenen Mixpunkten gelten beide Einsätze als Taktanfang. Lokale Drift wird bei ausreichenden Bassimpulsen taktweise berücksichtigt, sonst gilt das konstante Raster. Bis 12 % Tempoanpassung, danach Rückkehr über rund acht Takte. Nur Studio, keine Änderung am Sender.

**Übergangsmessung** mit python stream_probe.py --count 10 protokolliert die verwendeten Zeitpunkte in Sekunden relativ zum jeweiligen Mixstart und bei unzuverlässigen Ergebnissen einen Grund. Die Messung prüft die zeitliche Platzierung, keine musikalische Beatphase.

**Admin → Lokale Dienste** startet Dashboard oder Player einzeln neu. Der separate Windows-Watchdog prüft HTTP und versucht je Dienst bis zu drei automatische Starts in fünf Minuten, bei Terminalproblemen auch im Hintergrund. Bei Fehlern %LOCALAPPDATA%\\MusiCX\\pilot\\watchdog.log prüfen. Stop-MusiCX.cmd beendet die Überwachung vor den Diensten. Nur lokal verwenden.

**Systeminformationen** im Monitoring zeigen Betriebssystem, Architektur und Kerne. Restart-Dashboard.cmd aktualisiert nur das verwaltete Dashboard.

**[Admin](http://127.0.0.1:18081/#admin)** · Monatslimit, Zählrichtung und Netzwerkquelle einstellen. Das Monitoring zeigt Restvolumen, Gesamtsummen und die Systemausstattung. [Messgrenzen und Ausbauplan](docs/plan/ADMIN.md).

**Navigation** · Das [Dashboard](http://127.0.0.1:18081/#dashboard) zeigt Now Playing, Ausgangspegel und nächste Titel. Der Miniplayer bleibt beim Scrollen sichtbar. Ein Klick auf Cover oder Titel führt zurück zum Dashboard. Beide Player steuern dieselbe lokale Wiedergabe. Das [Live Studio](http://127.0.0.1:18081/#studio) zeigt den Mix Inspector, [Streaming](http://127.0.0.1:18081/#stream) die Verbindungen, den Puffer und den Systemstatus.

**Erneuter Start** · `Start-MusiCX.cmd` verwendet das bestehende Windows-Terminal-Fenster MusiCX. Ein erreichbarer Smart-Stream bleibt aktiv. Laufende Messungen mit Prozesssperre bleiben erhalten. Fehlende Prozesse starten neu, auch eine bereits abgeschlossene Messreihe. Für bereits laufende Webdienste ohne eigenen Tab öffnen sich reine Statusanzeigen. `Status-MusiCX.cmd` ergänzt nur die Anzeigen 02 und 03. Das Schliessen einer Statusanzeige lässt den Dienst weiterlaufen.

**Windows-Pilot** · `Start-MusiCX.cmd` oder `./Start-MusiCX.ps1` öffnet CMD-Tabs für Sender, Dashboard, Player, 48-Stunden-Test und zehn Übergangsmessungen im Windows-Terminal-Fenster MusiCX. Ohne Windows Terminal starten einzelne CMD-Fenster. Der Starter öffnet Docker Desktop bei Bedarf und das Dashboard im Standardbrowser. Er benötigt Python im PATH, die Docker-Linux-Engine und einen importierten Katalog. Laufende Dienste werden wiederverwendet. Messungen aus Versionen vor #90 erkennt der Starter unter Umständen nicht. `Stop-MusiCX.cmd` oder `./Stop-MusiCX.ps1` beendet die verwalteten Dienste. Die Ergebnisse abgeschlossener Messungen bleiben im Tab sichtbar. Für den bisherigen Hintergrundbetrieb ohne Messungen steht weiterhin `python musicx_launcher.py start` zur Verfügung.

**[Monitoring](http://127.0.0.1:18081/#system)** · Das Dashboard erfasst alle 30 Sekunden Streams und Hostwerte und hält sieben Tage in der lokalen SQLite-Datenbank neben dem Katalog vor. Die Verlaufsliste zeigt bis zu 100 beobachtete Abschnitte und Titelwechsel. Prüfverbindungen zählen mit. Die CPU- und RAM-Werte stammen vom Rechner des Dashboard-Prozesses. Docker-Zugriff ermöglicht Messungen an den Icecast-Netzwerkschnittstellen inklusive Protokollverkehr sowie die Grösse der beschreibbaren Container-Schichten. Die Speicherübersicht wird alle fünf Minuten aktualisiert. Auf dem Dashboard blendet «Werte» die Stereo-Pegelzahlen ein.

Die schematische Karte gruppiert aktive Player-Verbindungen lokal. Direkte Icecast-Zugriffe sind nicht kartiert. Optional verweist `MUSICX_GEO_CSV` beim Player auf eine lokale UTF-8-Datei mit den Spalten `CIDR,Ort,Breitengrad,Längengrad` ohne Kopfzeile. Der erste Treffer zählt. Private Adressen erhalten keinen Standort. `MUSICX_TRUSTED_PROXY` nur setzen, wenn ausschliesslich der bezeichnete Proxy den Player erreichen kann und er `X-Real-IP` immer überschreibt. Im lokalen Pilotbetrieb bleibt die Variable leer.

Dieser Teil von MusiCX soll auch dann Radio ausstrahlen, wenn die Programmplanung vorübergehend ausfällt. Dafür hält der Server Musik, freigegebene Beiträge und einen rollierenden Sendeplan lokal bereit.

**Konzeptstand v0.1 · 21.12.2026**  
Die Dokumente beschreiben den geplanten Betrieb. Der [interne Teststream](docs/TESTSTREAM.md) läuft als lokaler Pilot mit synthetischem Audio. Die Ausspielung eines Core-Plans ist noch nicht implementiert.

[Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/) · [Repository-Einstellungen](https://markuskeller8200.github.io/markussxch-musicx-streaming/einstellungen.html)

## Einstieg

[Hörerseite und iFrame](docs/PLAYER.md) mit kompakter Zeitanzeige unter der Steuerung über `python player.py` auf Port 18082 starten.

Für das laufend ergänzte Programm zuerst den lokalen Musikkatalog erstellen, dann `python pilot.py radio` und `python dashboard.py` starten.

[Auto-DJ, Outro-Cues, Mix-Countdown, Messreihen und Pufferprüfung](docs/AUTO-DJ.md)

[Lokale Musikbibliothek](docs/MUSIKBIBLIOTHEK.md) mit MP3-Import, Filtern und Vorhören. Der Katalog bleibt ausserhalb des Repositorys.

Für das [MusiCX-Dashboard](http://127.0.0.1:18081/) nach dem Start des Streams in einem zweiten Terminal `python dashboard.py` ausführen. [Anleitung](docs/TESTSTREAM.md#lokales-dashboard). Im [Live Studio](http://127.0.0.1:18081/#studio) zeigt der Mix Inspector beide Wellenformen und spielt den geplanten Übergang auf Wunsch lokal ab. Unter «Mix anpassen» kannst du eine eigene Variante pro Titelpaar speichern und mit dem Auto-DJ vergleichen. Der [Mix Inspector](docs/AUTO-DJ.md#live-studio) bietet fünf Übergänge und eine separate Basssteuerung zum lokalen Vorhören. «Warum diese Blende?» zeigt Timing, Tempo und Mixpunkte. Hörbewertungen lassen sich je Variante im lokalen Studio zusammenfassen. In der [Warteschlange](http://127.0.0.1:18081/#queue) kannst du die Reihenfolge lokal entwerfen und Übergänge vorhören. Der [Sendeplan](http://127.0.0.1:18081/#plan) zeigt denselben Entwurf auf zwei Decks. Der [Wochenplan](http://127.0.0.1:18081/#week) verwaltet wiederkehrende Sendefenster und DJ-Sets im Browser. Im [Set-Editor](http://127.0.0.1:18081/#sets) kannst du [M3U und M3U8 mit Mixmarken](docs/AUTO-DJ.md#dj-sets) importieren, Titel zuordnen, Mixmarken verschieben, Übergänge als Presets speichern und das ganze Set vorhören.

Mit Docker Compose und Python 3 startet `python pilot.py up` den [lokalen Teststream](http://127.0.0.1:18000/musicx.mp3). Vor dem Abhören die Lautstärke reduzieren. `python pilot.py down` beendet ihn.

- [Streamingkonzept und Speicherbudget](docs/KONZEPT.md)
- [Betrieb, Störungen und Abnahmetests](docs/BETRIEB.md)
- [Gemeinsame Schnittstelle im Hauptprojekt](https://github.com/MarkusKeller8200/markussxch-musicx/blob/main/docs/SCHNITTSTELLEN.md)
- [Beispielplan für den Integrationstest](https://github.com/MarkusKeller8200/markussxch-musicx/blob/main/examples/sendeplan.json)

[Core](https://github.com/MarkusKeller8200/markussxch-musicx) plant das Programm. Der Streamingserver prüft, aktiviert und protokolliert die Ausspielung. Originale werden in [TagStudioSX](https://github.com/MarkusKeller8200/markussxch-tagstudio) gepflegt. Musik, Backups und Zugangsdaten gehören nicht ins Repository.
