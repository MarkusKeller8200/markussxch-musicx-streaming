# Auto-DJ im lokalen Pilotbetrieb

## DJ-Sets

Im [Set-Editor](http://127.0.0.1:18081/#sets) startest du mit einer Titelsuche oder importierst eine M3U- oder M3U8-Datei mit höchstens 500 MP3-Einträgen und 1 MiB. M3U8 erfordert UTF-8. Für M3U ist zusätzlich Windows-1252 möglich. Die Datei wird im Browser gelesen. URLs, Netzwerkpfade, übergeordnete Verzeichnisse und HLS-Listen werden abgewiesen. MusiCX öffnet keine Dateipfade aus der Liste.

Für die Zuordnung zählen eindeutige Treffer im lokalen Katalog anhand von Interpret und Titel, Titel oder Katalog-ID. Ohne EXTINF dient der Dateiname ohne Endung als Hinweis. Wähle bei fehlenden oder mehrdeutigen Einträgen die betroffene Zeile aus und suche den passenden Titel. Reihenfolge und Wiederholungen bleiben erhalten.

Die eigene Erweiterung `#MUSICX` gilt für den folgenden Titel. In Sekunden bezeichnet IN den Einstieg, OUT das Ende inklusive Blende und FADE die Länge der ausgehenden Blende von 1 bis 16 Sekunden. Maximal drei Nachkommastellen mit Dezimalpunkt sind möglich. Ohne Marken gelten 0, Titellänge und 4 Sekunden. VLC-Optionen für Start und Stopp sind ebenfalls möglich. Andere Kommentare werden nicht als Mixdaten übernommen.

```m3u
#EXTM3U
#EXTINF:180,Test Duo - Signal 38
#MUSICX:IN=2,OUT=180,FADE=8
Audio/Signal 38.mp3
#EXTINF:210,Test Trio - Signal 39
#EXTVLCOPT:start-time=3
#EXTVLCOPT:stop-time=195
Audio/Signal 39.mp3
```

Im Beispiel spielt der erste Titel von 2 bis 180 Sekunden. Ab Sekunde 172 beginnt der zweite Titel an seiner Marke 3 s. Er endet bei 195 s. Die acht Sekunden Überlappung werden einmal abgezogen, der letzte Titel hat keine ausgehende Blende. Das ergibt 6:02 Minuten.

Wähle auf der Zeitachse den ausgehenden Titel. Ziehe den Blendenbeginn, das Ende von Deck A oder den Einstieg von Deck B auf den Wellenformen. Mit den Pfeiltasten verschiebst du die fokussierte Marke um 100 ms, mit Umschalt- und Pfeiltaste um 5 ms. BPM und Camelot helfen, das Titelpaar einzuschätzen. Die Vorschau passt das Tempo nicht automatisch an.

Du kannst für jeden Übergang Effekt und Bassverlauf wählen. Speichere häufig benutzte Einstellungen unter einem eigenen Namen und wende sie auf weitere Übergänge an. Die Presets bleiben lokal im Browser.

«Ganzes Set» startet die lokale Vorschau mit den ersten beiden Titeln. Weitere Titel lädt der Browser rund 30 Sekunden vor dem Einsatz nach. Falls ein Titel zu spät bereitsteht, stoppt die Vorschau mit einem Hinweis. Lass den Tab beim Vorhören geöffnet und im Vordergrund.

«Set speichern» sichert die Liste lokal im Browser. «Set aus Liste nehmen» belässt die aktuelle Fassung im Editor. Für «Im Wochenplan eintragen» müssen alle Titel und Zeiten gültig sein. Die Aktion speichert das Set und öffnet das Wochenformular mit einer Kopie der Reihenfolge und Mixmarken. Das vorgeschlagene Zeitfenster wird auf volle Minuten aufgerundet. Erst «Speichern» im Wochenplan legt die Wiederholung an. Die Planung steuert den Sender noch nicht.

## Wochenplan

### Einen Sendeblock an den Standalone-Controller übergeben

Für eine gespeicherte Sendung im Wochenplan die gewünschte Woche auswählen und «Export» beim Wochentag anklicken. Der Browser berechnet den Zeitpunkt in Europe/Zurich und schreibt eine JSON-Datei ohne Pfade und Audio. Eine fehlende Stunde beim Wechsel zur Sommerzeit wird abgewiesen. Für die doppelte Stunde im Herbst gilt der erste Termin.

Die Übernahme ist ein separater, bewusster Vorgang. Auf dem eingerichteten Controller mit derselben Bibliothek und identischen absoluten Pfaden ersetzt dieser Aufruf den bislang vorgemerkten Plan. Er überträgt bei Bedarf die MP3-Dateien des ausgewählten Ordners an die konfigurierte private Core-Instanz. Nur einen dafür freigegebenen Ordner verwenden.

```shell
python publish_plan.py "Musikordner" --set "musicx-set-JJJJ-MM-TT.json"
```

Genügend Vorlauf für Import und Synchronisation vorsehen. Der Export enthält einen einzelnen Termin. Die Wochenserie wird nicht automatisch veröffentlicht. Der Sender übernimmt wie bisher an einer Titelgrenze. Ein verspäteter Einstieg kann bereits abgelaufene Einträge überspringen. Fehlt eine ID oder reicht die Audiodauer nicht aus, wird kein neuer Plan veröffentlicht. Der Controller unterstützt hier einfache Blenden bis 15 Sekunden. Am letzten Ausstieg endet der Block ohne zusätzliche Überlappung. Ein anderer Titel der automatischen Rotation beginnt bei null. Die verbleibende Reserve wird automatisch aufgefüllt.


Im [Wochenplan](http://127.0.0.1:18081/#week) legt «+ Sendung» ein wiederkehrendes Zeitfenster an. Ein Klick ins Raster übernimmt Wochentag und Beginn im Halbstundenraster. Das Formular erlaubt minutengenaue Zeiten und mehrere Starttage. Ein früheres Ende liegt am Folgetag. Gleiche Anfangs- und Endzeiten sowie Überschneidungen sind gesperrt. Direkt angrenzende Sendungen sind zulässig. Änderungen gelten für die ganze Serie, auch wenn eine andere Woche angezeigt wird.

Zur Auswahl stehen Tagesverlauf, Ruhig, Tag, Club und DJ-Set. «Als DJ-Set planen» kopiert die Titel ab Position 4 der Warteschlange. Die vorgeschlagene Länge beruht auf geschätzten Vier-Sekunden-Blenden. Ein Set ohne Titelliste reserviert das Zeitfenster. Die Liste ist eine Kopie der Titelinformationen ohne Audiodateien und ohne nachträgliche Synchronisation.

Der Entwurf bleibt im Browser und steuert den Sender nicht. Die Vorschau verwendet Europe/Zurich. Bei der Zeitumstellung im Frühling entfällt ein Termin mit nicht existierendem Beginn oder Ende. Bei doppelt vorkommenden Uhrzeiten im Herbst gilt jeweils das erste Auftreten. Das Raster zeigt die Ortszeiten, Hinweise unter dem Raster zeigen abweichende Laufzeiten.

## Visueller Sendeplan

Der [Sendeplan](http://127.0.0.1:18081/#plan) zeigt die Warteschlange auf zwei abwechselnden Spuren. Orange Flächen markieren den gemeinsamen Mixbereich. Wähle einen Block, um Einsatz, Ende und eingehende Blende zu prüfen. Mit «Früher» oder «Später» oder durch Ziehen auf einen freien Block änderst du die Reihenfolge. Die ersten vier Blöcke bleiben geschützt. «Rückgängig» gilt in beiden Ansichten bis zur nächsten Aktualisierung des Plans oder zum Neuladen.

Die Zoomstufen zeigen 2, 15, 30 oder 60 Minuten. «Live» führt zur aktuellen Position zurück. Bis zum Signalabgleich ist die Skala relativ zum Titelbeginn. Danach zeigt sie Schweizer Ortszeit und nach Mitternacht das neue Datum. Eine aus dem Titelwechsel geschätzte Position ist mit ≈ gekennzeichnet. Die folgenden Zeiten bleiben vorläufig, da nur der erste Übergang mit den vorliegenden Mixpunkten berechnet wird.

## Warteschlange

Die [Warteschlange](http://127.0.0.1:18081/#queue) startet mit der Programmvorschau von bis zu zwölf Titeln. Aktueller Titel und drei angekündigte Titel bleiben fest. Verschiebe weitere Titel per Ziehen oder Pfeiltasten. «Zuerst» setzt einen Titel an die erste freie Stelle. Die Suche fügt Bibliothekstitel dort oder am Ende ein. Der lokale Entwurf fasst bis zu 40 Titel. «Rückgängig» nimmt den letzten Schritt zurück, «Zum Live-Plan» verwirft die Abweichungen. Der Browser speichert die Reihenfolge für die aktuelle Sendesitzung. Bei einem Planwechsel haben die frisch fixierten Titel Vorrang.

«▶ Mix» spielt den Übergang in den gewählten Titel lokal ab. Der erste Wechsel verwendet die verfügbaren Planzeiten. Weitere Wechsel nutzen vier Sekunden lineare Blende als Schätzung. Die Zeitspalte zeigt den Abstand ab Titelbeginn oder bei verfügbarer Synchronisation eine geschätzte Uhrzeit. Die Dauer bezieht sich auf den angezeigten Ausschnitt ab Beginn des aktuellen Titels. Die Bearbeitung bleibt zunächst lokal.

### Reihenfolge für den Sender übernehmen

Im lokalen Dashboard bei «MusiCX Radio» und «MusiCX Smart» die Reihenfolge prüfen, «In Sendepuffer übernehmen» drücken und bestätigen. Das ist eine Änderung der laufenden Sendung. Bei Smart werden die ersten drei Übergänge beibehalten und die weiteren anhand vorhandener, passender Analysen neu geplant. Ohne Analyse gelten die Standardblenden. Die manuell gesetzte Reihenfolge hat Vorrang vor der automatischen Auswahl. Ab dem Ende des Entwurfs folgen die übrigen Titel und die automatische Nachplanung. Entfernte Titel sind bei diesem Nachfüllen ausgeschlossen.

Der Server akzeptiert nur Katalog-IDs. Neue Titel müssen mindestens 30 Sekunden lang sein und Interpret, BPM und Camelot-Tonart besitzen. Der Entwurf darf bis zu 40 Titel umfassen. Der Puffer wird wie bei der normalen Nachplanung auf 49 Stunden beziehungsweise 51.5 Stunden für Smart ausgelegt. Die tatsächliche Laufzeit hängt von den Mixpunkten ab.

Der lokale Endpunkt `POST /api/queue` erwartet JSON mit der Sendesitzung `session`, der unveränderten Vorschau `base` und der vollständigen gewünschten Reihenfolge `ids`. Nur Anfragen vom lokalen Dashboard mit passendem Ursprung und `X-MusiCX: queue` werden akzeptiert. Während des Kopierens wird die bisherige Playlist weiter gelesen. Bei geändertem Titel, neuer Sendesitzung oder konkurrierender Planung den Live-Plan erneut prüfen. Der normale Auto-DJ, Adaptive und externe Sender sind von dieser Schaltfläche ausgenommen.

## Live Studio

«Warum diese Blende?» erläutert die geplante Länge. Bei adaptiven Übergängen prüft der Auto-DJ 32, 16 und 8 Beats, unter anderem die Dauer, die Phasenänderung über die ganze Blende (höchstens 105 ms) und die verfügbare Struktur. Ohne ausreichende Daten nennt der Inspector nur die geplante Stufe. Die Timingampel verwendet die unten beschriebenen Grenzen für die geschätzte maximale Abweichung bzw. separat für den gemessenen Einsatz. Camelot ist eine zusätzliche Orientierung. Eine Gesangsanalyse steht noch aus. «Nach Outro» weist auf eine späte Blende im geladenen Plan hin.

Neue Messreihen speichern im Feld `transition` die lokalen IDs A und B, Ende A, Einstieg B und Blendenlänge in Sekunden. Die Zuordnung vergleicht alle fünf Werte mit dem Auto-DJ-Plan. Das identifiziert die Variante, nicht einen bestimmten Sendezeitpunkt. Ältere Daten bleiben ohne Zuordnung.

Bei 👎 lassen sich mehrere Gründe auswählen. Daumen und Auswahl bleiben zunächst lokal im Browser. «Im Studio speichern» überträgt die aktuelle Bewertung an das lokale Dashboard. Eine erneute Speicherung ersetzt die Meinung für diese Kombination von Titeln, Zeiten und Effekten. Die Rücknahme im Browser betrifft nur den Browser. «Hörbewertungen im Studio» zählt gespeicherte Varianten und Gründe. Die Datenbank `studio-reviews.sqlite3` liegt neben dem lokalen Rotationsstatus. Es werden keine Audiodaten oder Titeltexte gespeichert. Der Auto-DJ ändert durch diese Bewertungen keine Einstellungen.

Wähle unter «Vorhören» zuerst die Vorgabe und danach den Bassmodus. «Basswechsel» kombiniert gerundete Lautstärkekurven mit «Tauschen». Die anderen Vorgaben starten ohne Bassfilter. «Hoch zu Tief» filtert die Höhen von A heraus, «Tief zu Hoch» die Tiefen. «Echo-Out» fügt zwei verzögerte Wiederholungen hinzu. Die Effekte gelten nur für die aktuelle Vorschau. Ein Titelwechsel setzt sie zurück.

Die weisse Linie zeigt die Lautstärke, die orange Kurve die Bassabsenkung bei 150 Hz. «Keine» lässt den Bass unverändert. «Crossfade» senkt A über die ganze Blende um 24 dB ab und hebt B aus der Absenkung an. «Einblenden» bearbeitet nur B, «Ausblenden» nur A. «Tauschen» wechselt innerhalb von 12 ms, «Tauschblende» über ungefähr einen Beat. Plus und Minus verschieben diesen Wechsel in Beat-Schritten. Ohne Tempo liegt er in der Mitte. «Manuell» erlaubt getrennte End- und Anfangspegel von −36 bis 0 dB. Die Hörbewertung bleibt im Browser je Titelpaar, Zeiten und Effektkombination. Erneuter Klick entfernt sie.

Der Inspector hebt jeden vierten Rasterschlag hervor. Die tatsächliche Takt-Eins ist unbekannt. «Planraster» kennzeichnet eine Schätzung aus Mixpunkt und Tempo. Intro und Outro erscheinen nur bei vorhandenen Daten im sichtbaren Ausschnitt.

Der letzte Stream-Messwert gehört zur Messreihe und ist vom kommenden Titelpaar unabhängig. «Messreihe laden» liest die letzte Zeile einer lokalen JSONL-Datei bis 1 MiB als Momentaufnahme. Neuladen der Seite schaltet zurück auf die automatische Anzeige. Vorläufige Orientierung für den Betrag des Versatzes von Deck B gegenüber dem Plan gilt bis 20 ms als gering, bis 40 ms als prüfenswert und darüber als auffällig. Unsichere Werte bleiben neutral. Die Messung erfasst keine Drift innerhalb der Blende.

Mit «Mix anpassen» stellst du den Blendenbeginn auf Deck A, die Blendenlänge von 1 bis 16 Sekunden und den Einstieg auf Deck B ein. Die Tasten für Deck B verschieben den Einstieg in 5-ms-Schritten. Die Blende beginnt spätestens am gültigen Outro-Cue. Für die Vorschau bleiben vier Sekunden vor und nach der Blende frei.

Gültige Änderungen speichert der Browser für das Titelpaar in dieser Reihenfolge. Öffne «Mix anpassen» nach dem Neuladen erneut. Wechsle zwischen «Auto-DJ» und «Eigener Mix» und wähle jeweils «Mix vorhören». «Zurücksetzen» löscht die eigene Variante für dieses Paar. Der Sendeplan bleibt unverändert.

Im [Live Studio](http://127.0.0.1:18081/#studio) zeigt der Mix Inspector die lokalen Wellenformen für den auslaufenden Titel A und den Folgetitel B. Die gemeinsame Achse beginnt den Mix bei 0 Sekunden. Die Linien zeigen die geplanten linearen Blenden, gelbe Markierungen die Cues. Beatlinien erscheinen nur bei vorliegendem Raster. Die Tempoabweichung ist eine Prognose. Zoom verkürzt den Kontext auf jeder Seite von acht auf anderthalb Sekunden.

**Mix vorhören** lädt beide Originalspuren lokal in den Browser. Die Vorschau beginnt vier Sekunden vor dem Mix und endet vier Sekunden danach. Sie nutzt den Regler im Bereich Now Playing und stoppt beim Verlassen des Studios oder beim Wechsel des Titelpaars. Vorhören und Mixvorschau schliessen einander aus. Die lokale Mischung enthält weder die Normalisierung von Liquidsoap noch die MP3-Kodierung des Senders. Sie kann deshalb anders klingen als das Sendesignal.

Die Pegelanzeige dekodiert den lokalen 192-kbit/s-MP3-Stream in kurzen Abschnitten und läuft bei sichtbarem Dashboard unabhängig von der Hörlautstärke. Sie zählt als zusätzliche Hörverbindung. Nach zwei Sekunden unter −60 dBFS erscheint ein Stillehinweis. Bei fehlenden Daten oder Abbruch erscheint ein Verbindungsfehler. Diese Anzeige ist kein lückenloses Messprotokoll. Beim Wechsel in die Bibliothek oder einen Hintergrund-Tab pausiert sie. Das Dashboard verwendet den gleichen Streamausschnitt für den Zeitabgleich.

Lokale Tests mit `node tests/studio.test.cjs` prüfen Pegel, Zeitachse, Vorschau und mehrdeutige Signalstellen.

## Spätester Blendenbeginn im Smart-Modus (#75)

Die Blende beginnt spätestens am gültigen Outro-Cue. Der Import liest die Serato-Markers2-Namen Outro, Outro Cue, Mix Out, Mix-Out und Mixout unabhängig von Gross- und Kleinschreibung. Der früheste passende Punkt zwischen zwölf Sekunden nach Titelstart und dem Dateiende hat Vorrang. Energy-Marker und unbenannte Cues bleiben gewöhnliche Markierungen. Beim nächsten Laden des Katalogs werden alte Zeitdaten einmal neu eingelesen.

Ohne benannten Cue dient das Ende des letzten starken Signalabschnitts im letzten Titeldrittel als Schätzung, sofern die analysierte Dauer höchstens eine Sekunde abweicht. Eine adaptive Blende rückt nötigenfalls zum vorangehenden Beat. Eine Standardblende beginnt spätestens am Grenzpunkt und dauert vier Sekunden. Sie zählt weiter als Standardblende. Fehlen beide Angaben, bleibt der bisherige Ablauf bestehen. Die frühere Ausblendung verkürzt die effektive Programmreserve. Das Dashboard berücksichtigt das neue Ende im Puffer und im Countdown.

## Now Playing

Das Studio zeigt Spielzeit, vollständige Tracklänge, Restzeit bis zum geplanten Ausstieg und einen Countdown zum Beginn der Blende. Die Mix-Uhrzeit gilt für Zürich. Beim Öffnen lädt das lokale Dashboard die aktuelle MP3 und vergleicht ihre Energie mit einem kurzen Streamausschnitt. Das erzeugt eine zusätzliche lokale Hörverbindung. Ohne zuverlässigen Treffer erscheint der geplante Mixpunkt im Titel, nach einem beobachteten Titelwechsel zunächst eine Näherung. Die Anzeige kann durch Stream- und Browserpuffer um Sekunden abweichen.

## Einen echten Wechsel messen

Für eine Serie `python stream_probe.py --count 10` ausführen. Die Probe überspringt Standardblenden und schreibt die Ergebnisse lokal neben rolling.json als mix-probe-*.jsonl. Eine Messung mit unklarem Ergebnis zählt zum Umfang, bleibt aber aus Median und Spannweite ausgeschlossen. Die Wartezeit ist auf eine Stunde je angeforderter Messung im Gesamtbudget begrenzt. Bei einem Quellenwechsel endet die Serie. Der Einzelaufruf bleibt unverändert.

Im Projektordner während eines adaptiven Übergangsplans `python stream_probe.py` in einer separaten lokalen Konsole starten. Der Stream muss mit 192 kbit/s laufen, MUSICX_FFMPEG hat Vorrang vor PATH. Unter Windows nutzt die Probe bei fehlendem FFmpeg oder einem WindowsApps-Alias die vorhandene FFmpeg-Datei von DJOID unter Program Files, sofern vorhanden. Fehler nennen den betroffenen Schritt und den Systemcode. Mindestens sechs Sekunden vor Beginn der Blende starten. Die Prüfung zählt vorübergehend als zusätzlicher Hörer. Die Musik und die letzten 80 Sekunden des Streams plus 32 Sekunden Nachlauf werden nur im Arbeitsspeicher ausgewertet. Der Dauertest kann parallel weiterlaufen.

Zwei jeweils zwei Sekunden lange Ausschnitte vor der Blende und zwei danach werden per Vorzeichenvergleich im dekodierten Ausgang gesucht. Bei mehrdeutigen Treffern, schwacher Übereinstimmung oder über 5 ms Abweichung der beiden Anker eines Decks erscheint `reliable: false`. Positive Werte von `deck_b_ms` bedeuten einen gegenüber dem Plan verspäteten Einsatz von B. Das ist der relative Versatz der Quellaufnahmen, keine Bewertung der musikalischen Beatphase. Ein Planwechsel, fehlender Zugriff oder ein ungeeigneter Titel kann eine erneute Messung erfordern.

## Timing am Ausgang prüfen (#68)

Der MP3-Test spielt vier identische Paare in derselben Sitzung aus. Beim zweiten und vierten Paar beginnt Deck B 20 ms weiter in der Datei. Damit sollte die zugehörige Markierung früher eintreffen. Das Protokoll `Cue +20 ms` enthält alle drei Messwerte je Wechsel. `improved` setzt voraus, dass beide korrigierten Wechsel an allen Messpunkten einen kleineren absoluten Versatz als alle Messpunkte des vorangehenden Referenzwechsels zeigen. Ein negatives Ergebnis ist zulässig. Eine Korrektur wird nicht automatisch in die Rotation übernommen.

`python pilot.py test` startet isolierte Docker-Testdienste auf Port 18001. Zu den beiden Prüftönen kommen drei gleichzeitige Markierungen pro Deck mit 1600 bzw. 2400 Hz. Die erste Blende verwendet WAV und sechs Sekunden, die zweite MP3, gebrochene Cue-Zeiten und 32 Beats bei 127 BPM. Beide verwenden den regulären Liquidsoap-Mix und den dekodierten Icecast-MP3-Ausgang. Die Messung sucht in 5-ms-Schritten nach den Markierungen. Positive Werte bedeuten einen späteren Einsatz von Deck B. Fehlende oder mehrdeutige Marker sowie Abweichungen über 40 ms lassen die Prüfung scheitern. Die Messung prüft die Ausspielung. Ob die musikalischen Beats im Katalog richtig erkannt wurden, muss getrennt geprüft werden.

## Phase 1 · Mix und Puffer prüfen

Im Auto-DJ zeigt der nächste Dashboard-Prozess bei vier Sekunden Standardblende den Grund für das aktuelle Paar. Nach einer Planänderung wird der gespeicherte Folgetitel geprüft. Eine noch fehlende Zuordnung bedeutet keine bestätigte adaptive Blende.

`python mix_audit.py --samples 12` zählt alle Entscheidungen und prüft die ersten zwölf adaptiven Paare aus den lokalen Radiokopien mit FFmpeg. Position 1 ist das erste Paar der Momentaufnahme. Mit `--samples 0` entfällt das Dekodieren. Die Rotation bleibt unverändert.

- `phase_ms` schätzt den Versatz der Bassimpulse des Folgetitels gegenüber dem auslaufenden Titel zu Beginn, Mitte und Ende der Blende. Ein positiver Wert bedeutet später. Die Auflösung der Hüllkurve beträgt 10 ms. Lokale Fenster reichen bis zu vier Beats in beide Richtungen. Schwache Impulse ergeben null (JSON). Auch Offbeats können dominante Impulse sein.
- `level_delta_db` vergleicht mittlere Absolutwerte der Mono-Hüllkurven fünf Sekunden nach und vor der Blende. Negative Werte bedeuten einen leiseren Einstieg. Das Verfahren misst weder LUFS noch den normalisierten Ausgang.
- Über 60 ms oder 4 dB Betrag markieren Kandidaten für den Hörvergleich. Diese vorläufigen Schwellen verändern keine Cues. Für die Abnahme sind Messungen am gesendeten Mix nötig.

Das Feld `trial` dient dem Offline-Vergleich (#68). Nur bei drei verwertbaren Messpunkten und einem Versatz über 60 ms prüft das Programm den bisherigen und kürzere Mixe mit festem Ausstieg. Ohne verwendete Cue-Marken darf der Einstieg um höchstens 80 ms korrigiert werden. Innerhalb eines ausreichend langen Intros wird zusätzlich ein Einstieg vier Beats später geprüft. Ein Vorschlag erfordert an allen drei Punkten höchstens 45 ms geschätzten Versatz. Ein leeres Ergebnis kann auch bedeuten, dass keine sichere Alternative gefunden wurde. Die Bewertung nutzt dieselben Bassimpulse wie die Auswahl, eine unabhängige Hörprobe bleibt nötig. Eine Übereinstimmung der musikalischen Taktanfänge ist damit nicht belegt.

`python live_check.py` aus einer lokalen Konsole mit Zugriff auf Icecast starten. Dashboard und Sender weiterlaufen lassen. Das Programm prüft im Minutenabstand den Mount und die verbleibende Planung. Es schreibt Zeit, Quellenstart, Restpuffer und Planindex in eine neue lokale JSONL-Datei neben rolling.json. Nach 48 Stunden müssen alle Stichproben vorliegen, die Quelle gleich bleiben, die Reserve mindestens 48 Stunden betragen und mindestens eine Zunahme sichtbar sein. Eine Lücke über 90 Sekunden macht den Lauf ungültig. Die Stichproben erkennen keine kurzen Audioaussetzer oder Stille. Ohne gültige erste Messung startet kein Lauf.

## Intelligente Übergänge

Den Katalog einmal einlesen. Für die Audioanalyse muss FFmpeg im Suchpfad oder über die Umgebungsvariable `MUSICX_FFMPEG` erreichbar sein. Einen laufenden Dashboard-Prozess vorher stoppen. `python pilot.py smart` nutzt den vorhandenen Radiopuffer oder legt ihn neu an. Danach `python dashboard.py` starten. Die Umstellung startet die Quelle neu. Für die feste Vier-Sekunden-Blende `python pilot.py radio` verwenden.

Der Modus plant 51,5 Stunden vor Abzug von Schnitten und Blenden. Die Anzeige im Dashboard berücksichtigt die berechneten Übergänge und zeigt den Plan, keine Messung der Ausgabe. Der laufende Titel zählt nicht zum Vorrat.

MusiCX liest optional den lokalen TagStudioSX-Wellenformcache unter `~/TagStudio/cache/wave` oder `MUSICX_WAVE`. Die Zuordnung folgt dem Audio-Schlüssel aus [waveform.py](https://github.com/MarkusKeller8200/markussxch-tagstudio/blob/main/waveform.py). Mindestens 0,60 Sicherheit, höchstens 1 BPM Unterschied zum Tag und eine Bestätigung der Phase durch den Bass am Anfang und Ende sind für die Übernahme eines externen Rasters erforderlich. Sonst verwendet MusiCX die lokal geschätzte Phase. Der Cache und die Originale werden nur gelesen. Nach Änderungen an den Analysewerten kann bei gestopptem Dashboard die lokale Datei `grids-v2.json` im MusiCX-Cache entfernt und der Smart-Modus neu gestartet werden.

Die Audioanalyse bestimmt anhand des Pegelverlaufs mögliche Intros, Breaks und Outros. Sie bevorzugt passende Cues nahe den Rändern und begrenzt Schnitte auf acht Sekunden je Seite. Bei ausreichender Sicherheit werden 8, 16 oder 32 Beats überblendet. Die rechnerische Phasenabweichung durch unterschiedliche Tempi darf an den Rändern höchstens 52,5 ms betragen. Dies ist eine Schätzung bei konstantem Tempo. Es gibt kein Time-Stretching, keine automatische Erkennung der Takteins und keine Garantie gegen überlappenden Gesang. Bei unsicherer Analyse greift die normale Vier-Sekunden-Blende.

## Radio mit laufender Ergänzung

Bei vorhandenem Katalog und laufendem Docker Desktop `python pilot.py radio` ausführen, danach `python dashboard.py` starten und geöffnet lassen. Das [Dashboard](http://127.0.0.1:18081/#autodj) zeigt den aktuellen Titel und die Vorschau. Die Auswahl berücksichtigt das lokale Datum und die Uhrzeit des Rechners. Ab 02 Uhr liegt das Tempoziel bei 119 BPM, ab 09 Uhr bei 124 und ab 18 Uhr bei 128. Abweichungen sind zugunsten kompatibler Übergänge möglich. Ein manueller Profilwechsel behält den aktuellen und die nächsten drei Titel bei.

Der Plan umfasst rechnerisch 49 Stunden inklusive Reserve. Das Dashboard prüft alle 20 Sekunden den Titel und ergänzt nach Titelwechseln den Plan. Ohne Dashboard oder bei nicht erkannter Titelmeldung wiederholt Liquidsoap die letzte lokale Liste. Am Ende dieser Ersatzschleife ist ein harmonischer Anschluss nicht garantiert. Die Pegelregelung von Liquidsoap zielt auf −15 dB mit maximal 3 dB Anhebung und 10 dB Absenkung. Das ist keine LUFS-Messung.

Der Import liest TAGSTUDIO_BEATGRID und unterstützte Serato BeatGrid- und Markers2-Daten. Das Raster verfeinert die Tempoauswahl. Cues dienen der Anzeige. Die vier Sekunden Überblendung bleiben zeitgesteuert.

Pro Radiostart entsteht ein neuer Ordner `radio-*` im MusiCX-Cache, der durch Nachladen bis zur Grösse der Bibliothek anwachsen kann. Vor jedem Kopiervorgang werden zwei GiB Reserve eingeplant. Alte Ordner bleiben erhalten. Erst nach dem Stoppen entfernen. Bei Änderungen an den MP3s den Katalog und den Radiopuffer neu erstellen. Die Dateien `timings.json` und `rolling.json` bleiben lokal.

## Vier-Stunden-Pilot

Docker Desktop starten. Bei noch fehlendem Katalog einmal `python music_library.py "D:\Musik"` mit dem eigenen Musikordner ausführen. Nach Änderungen an der Sammlung neu einlesen.

1. Optional mit `python autodj.py` einen Beispielplan berechnen.
2. Mit `python pilot.py dj` die Testtöne durch eine neue Musikauswahl ersetzen. Der Stream wird beim Wechsel kurz unterbrochen.
3. In einer zweiten Konsole `python dashboard.py` starten und das [Dashboard](http://127.0.0.1:18081/#dashboard) öffnen. Bei erkanntem Titel erscheinen drei Folgetitel.
4. Mit `python pilot.py up` zu den Testtönen zurückkehren.

Die Auswahl bildet eine Schleife von mindestens vier Stunden nach berechneter Laufzeit. Liquidsoap überblendet vier Sekunden. Auch vom Ende zum Anfang gelten höchstens vier BPM Differenz, kompatible Camelot-Tonarten und sechs andere Titel zwischen erkannten gleichen Interpreten. Die Regeln gelten pro Rotation. Die Laufzeit kann bei geschätzten MP3-Längen und tatsächlichen Übergängen abweichen. Beatgrid und Cue-Punkte werden noch nicht verwendet.

Jeder Start erzeugt einen neuen Ordner `mix-*` im lokalen MusiCX-Cache unter Windows im temporären Benutzerverzeichnis, unter Linux in `~/.cache/MusiCX`. Nur die ausgewählten MP3-Dateien werden kopiert und schreibgeschützt in Liquidsoap eingebunden. Der aktuelle Plan liegt in `rotation.json`. Alte Kopien bleiben liegen. Nach dem Stoppen können ungenutzte Mix-Ordner manuell entfernt werden. Musik, Katalog und Plan bleiben lokal.
