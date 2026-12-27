# Live-Eingänge für Mixxx und VirtualDJ

## So funktioniert die Übernahme

Das Studio spielt weiter Musik, bis ein angemeldeter DJ ein hörbares MP3-Signal liefert. Dann pausiert das Programm. Nach der Sendung läuft das Lied an derselben Stelle weiter. Die Adresse für die Hörer bleibt gleich. Teste das zuerst im isolierten Pilotbetrieb. Die öffentliche Ausstrahlung bleibt gesperrt.

## Studio einrichten

Voraussetzung ist das [lokale HTTPS-Portal](PORTAL-060.md) mit einem persönlichen Benutzerkonto. Verwende das Standalone-System. Der Live-Eingang ist standardmässig ausgeschaltet.

1. Lege ausserhalb des Repositories ein eigenes geschütztes Verzeichnis an. Setze `MXT_DJ_DIR` in der lokalen Compose-Umgebung auf dessen absoluten Pfad. Ein Konto bekommt genau einen Mount. Verwende einen neutralen Namen aus Buchstaben, Ziffern, Bindestrich und Unterstrich.
2. Rufe im interaktiven Terminal `python live_profiles.py VERZEICHNIS PORTALMAIL NAME` mit den eigenen Werten auf. Erzeuge im Passwortmanager ein eigenes, zufälliges Sendepasswort mit 24 bis 128 sichtbaren ASCII-Zeichen ohne Leerzeichen. Gib es zweimal verdeckt ein. Teile es über einen geschützten Kanal mit der berechtigten Person. Das Programm gibt es nicht aus. Ein erneuter Aufruf ersetzt den bisherigen Zugang für neue Verbindungen. Ein aktiver DJ muss die Verbindung beenden. Portalzugang und Sendeschlüssel sind unabhängig. Bei einem Austritt auch den Sendeschlüssel ersetzen.
3. Für Linux muss die Container-UID 10001 die Verzeichnisse betreten und die Dateien lesen können. Führe die Einrichtung mit der passenden UID durch oder vergebe gezielte Leserechte. Der Sender liest `sender.json`, das Portal erhält nur den Unterordner `portal` mit den Zuordnungen. Kopiere weder Schlüssel noch Kontodateien in Git.
4. Starte im separaten Testprojekt mit den vorhandenen Portal- und TLS-Einstellungen. Der Befehl erstellt die betroffenen Container neu. Ein bereits laufender Sender kann dabei unterbrochen werden.

```sh
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.portal.yaml -f compose.live.yaml up -d --build
```

Der Port ist nur an die lokale Adresse 127.0.0.1 gebunden. `MXT_DJ_PORT` legt den lokalen Port fest (Standard 18091). Der Dienst `dj-bridge` verbindet diesen Port ausschliesslich mit `sender:8091`. Er erhält keine Profil- oder Schlüsseldateien. Der Sender bleibt im internen Netz. Die Anmeldung über den Icecast-Eingang erfolgt ohne eigene Transportverschlüsselung. Verwende für entfernte Tests einen geschützten Tunnel. Öffne den Eingang nicht zum Internet. Bei abweichender Zuordnung setzt die Studioleitung `MXT_DJ_HOST` und `MXT_DJ_PUBLIC_PORT` auf die aus Sicht des DJs erreichbaren Werte. Nach Umgebungsänderungen die Compose-Konfiguration erneut anwenden. Die Seite lädt Profile bei jedem Aufruf neu.

### Update der ersten Testversion

Richte vor der nächsten Anmeldung jedes bestehende DJ-Profil mit demselben Namen und einem neuen Sendepasswort ein. Der Sender akzeptiert nur das neue Format mit scrypt und individuellem Zufallswert. Alte Einträge werden abgewiesen. Das Portalkonto bleibt bestehen. Siehe [#247](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/247) und [#248](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/248).

## Spontanes DJ-Set

[Kurzanleitung für beide Programme und Jingle-Ablage](../../Jingles/README.md). Bei VirtualDJ prüfen, ob die installierte Version IceCast mit MP3 anbietet. Der Eingang unterstützt kein OGG. Die folgende Hörprobe für den klassischen Eingang separat ohne das DJ-Session-Modul durchführen.

## Geführte Hörprobe

**Nur im isolierten Studio testen.** Die drei Prüftöne gehen über den laufenden Sender an alle verbundenen Hörer. Die öffentliche Ausstrahlung bleibt gesperrt.

1. Öffne nach der Anmeldung **Live-Eingänge** und wähle Mixxx oder VirtualDJ. Speichere die sechs Sekunden lange WAV-Datei. Sie wird im Browser erzeugt.
2. Lade sie ins gewählte DJ-Programm. Schalte automatische Tempoanpassung, Effekte und Wiederholung für diesen Test aus.
3. Setze Kopfhörer auf und starte **Hörprobe**. Lass die Seite im Vordergrund sichtbar. Sie öffnet einmal den bestehenden Hörerstream im Portal. Der Browser prüft den Ton lokal und benötigt kein Mikrofon.
4. Warte auf die Musik. Starte die Übertragung im DJ-Programm und spiele die Datei sofort ab. Drei Sekunden Stille können den Eingang bereits schliessen.
5. Beende die Übertragung nach der Datei. Wegen des Puffers kann die Anzeige einige Sekunden später folgen. Bei «3 von 3» ist die passende Tonfolge angekommen. Höre nach, ob das Lied an der pausierten Stelle weiterläuft. Die Wiedergabe der Hörprobe endet 30 Sekunden nach Erkennung oder nach zwei Minuten ohne Treffer.
6. Wiederhole mit der Datei des zweiten Programms. Halte pro Programm Version, empfangene Töne, Rückkehr zur Musik und allfällige Unterbrüche im jeweiligen Issue fest. Keine Passwörter oder Kontodaten eintragen.

Die Tonfolge erkennt keine Softwareidentität. Ein automatisch abgespielter Test ersetzt die persönliche Hörprobe mit [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71) und [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72) nicht. Für [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128) prüft die Linux-Umgebung zusätzlich ein zweites Profil mit abweichender Adresse und Port im neu gestarteten HTTPS-Portal. Die Installation auf einem VPS bleibt offen.

## Sendung testen

1. Melde dich im Portal an. Öffne **Live-Eingänge** im Menü oder über die Hilfe. Wenn eine Angabe fehlt, siehst du den Namen der Einstellung. Im öffentlichen Player gibt es keine Verbindungsdaten.
2. Wähle [Mixxx](https://manual.mixxx.org/2.4/de/chapters/livebroadcasting) oder [VirtualDJ](https://virtualdj.com/manuals/virtualdj/settings/broadcast.html). Übernimm die Werte einzeln. Wähle Icecast, MP3, Stereo, 44,1 kHz und 192 kbit/s. Gib das persönliche Sendepasswort ein.
3. Öffne den bisherigen Player mit Kopfhörern. Merke dir Titel und Position. Starte die Verbindung zunächst mit Stille, dann mit einem eigenen Prüfton. Hörbarer Ton übernimmt automatisch. Aktualisiere die Statusanzeige unter Live-Eingänge. Prüfe, dass nur der Prüfton läuft und ein zweiter Sender abgewiesen wird.
4. Beende die Übertragung regulär. Wiederhole mit Verbindungsabbruch. Prüfe jeweils die Fortsetzung des Titels und den nächsten Titel ohne Neuladen des Players.

## Grenzen und Nachweise

- [Mixxx #71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71) und [VirtualDJ #72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72) nutzen einen gemeinsamen Eingang. Der Sender speist Live-Ton in denselben MP3-Encoder ein. Bei leerem Empfangspuffer kehrt er zur Musik zurück. Längere Stille beendet die Einspeisung. Die Position bleibt im laufenden Decoder erhalten. Ein Neustart des Senderprozesses während der Übernahme ist davon ausgenommen.
- Der laufende Plan verschiebt sich um die Live-Dauer. Vollständig abgelaufene Termine werden beim Erreichen übersprungen und protokolliert. Eine neue Planrevision kann am nächsten Titelwechsel übernehmen. Für eine sekundengenaue Nachricht während einer Live-Sendung ist der DJ verantwortlich.
- [Verbindungshilfe #128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128) nutzt die angemeldete Identität. Das Portal zeigt keine Passwörter. Die Statusanzeige bezieht sich auf den ganzen Sender.
- Automatisierte Prüfungen decken MP3-Dekodierung, Stille, Unterbrechung, konkurrierende Quellen, abgelaufene Termine und die persönliche Hilfe ab. Offen bleiben die Hörproben mit beiden DJ-Programmen und der Test auf einem echten VPS. Die simulierte Adressänderung ersetzt diesen Test nicht.

## Automatischer Test vom Eingang bis zum Hörer

Im isolierten Linux-Test startet `ci_standalone.py` ein temporäres Studio. Das Portal zeigt nach einem Profilwechsel beim nächsten Aufruf den neuen Mount. Der Test meldet sich anschliessend mit diesem Profil am lokalen Eingang an. Beide Verbindungen gehen durch die Brücke an den Sender.

`ci_live.py` öffnet einmal den HTTPS-Hörerstream. Im dekodierten Ton müssen nacheinander Musik aus dem Testplan (440 oder 660 Hz), 970 Hz über SOURCE, erneut der Testplan, 1250 Hz über PUT und zum Schluss wieder der Testplan messbar sein. Für jede Phase wird eine Sekunde geprüft. Ein Abbruch des Hörerstreams lässt die Prüfung fehlschlagen.

Dieser Versuch verwendet synthetische Quellen. Für die Abnahme mit den echten DJ-Programmen bleiben [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71) und [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72) offen. Der Vergleich des lokalen Profils mit der VPS-Installation gehört zu [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128).
