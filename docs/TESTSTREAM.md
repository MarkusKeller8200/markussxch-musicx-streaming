# MusiCX Streaming lokal testen

Der Pilot (#7) nutzt eine lokale WAV-Schleife mit zwei sanft ein- und ausgeblendeten Sinustönen. Alle zwei Sekunden wechselt die Frequenz zwischen 440 und 660 Hz. Vor dem Abhören die Lautstärke reduzieren. Es werden keine Musikdateien oder Zugangsdaten benötigt.

## Pegel am Streamausgang

Bei einer neuen Messreihe mit `python stream_probe.py --count 10` liest die Probe zusätzlich den bereits empfangenen MP3-Ausschnitt aus. Bei eindeutigen Zeitankern und höchstens 60 ms Startabweichung misst sie den Stereo-Effektivwert über je zwei Sekunden vor, mittig in und nach der Blende. Der Messverlauf zeigt die drei Werte in dBFS RMS und markiert eine Spannweite über 4 dB zum Gegenhören. Stille, fehlende Zeitfenster und unsichere Messungen liefern keinen Pegelvergleich.

Das ist der dekodierte Stream inklusive der Verarbeitung des Senders. Die Quelldateien prüft separat `mix_audit.py`. Die Anzeige liefert keine integrierte Lautheit in LUFS und ändert die Verstärkung nicht. Die Messreihe speichert Zahlen, kein Audio.

### Pegel bei der Mixpunktwahl

Der adaptive Auto-DJ schätzt vor dem Rendern den Pegelabstand aus den vorhandenen Mono-Analysefenstern der beiden Quellen. Er vergleicht zwei Sekunden vor dem Übergang mit zwei Sekunden danach und berücksichtigt die Tempoautomatik. Das ist eine Prognose vor EQ und Kodierung.

Über 4 dB Abstand prüft der Auto-DJ nahe Varianten mit höchstens zwei Takten Verschiebung insgesamt. Nur bei sicherem Raster, höchstens 20 ms geschätztem Versatz zwischen den Decks, höchstens 5 ms Verschlechterung und mindestens 2 dB Verbesserung auf maximal 4 dB darf der Pegel die Auswahl ändern. Bei markierten Cues, Phrasenvorgaben, manuellen Eingriffen und zu leisen oder fehlenden Fenstern bleibt die Pegelwahl aus. Die Verstärkung bleibt unverändert. Eine Auswahl aus Pegelgründen erscheint in der Begründung des Auto-DJ.

## Start

Voraussetzungen sind Python ab 3.10 und Docker mit Compose v2 oder neuer und Linux-Containern. Im Stammordner des Streaming-Repos ausführen. Der erste Build lädt Debian-Pakete aus dem Netz.

```console
python pilot.py config
python pilot.py up
```

[Stream im Browser oder in VLC öffnen](http://127.0.0.1:18000/musicx.mp3). Liquidsoap kodiert Stereo mit 44,1 kHz und 192 kbit/s. Icecast stellt den Mount lokal bereit. Mit `python pilot.py down` beide Container stoppen und entfernen. Bei einem belegten Port den Konflikt zuerst klären.

## Abnahme

```console
python -m unittest discover -s tests
python pilot.py test
```

Der Integrationstest startet ein eigenes Compose-Projekt auf 127.0.0.1 Port 18001, prüft die Bindung und den MIME-Typ und liest 192 000 Bytes. FFmpeg dekodiert sie im Quellcontainer. Mindestens sieben Sekunden dekodiertes Audio und beide Frequenzen sind erforderlich. Danach räumt der Test seine Container auf. Bei Fehlern erscheinen die letzten Logzeilen. Der Test benötigt weder Soundkarte noch Core.

## Grenzen

Die Ports sind nur an die IPv4-Loopback-Adresse gebunden. Die Container teilen sich einen pro Start erzeugten Quellschlüssel. Docker-Administratoren können die Umgebung einsehen. Dieser Aufbau ist nur für isolierte Tests vorgesehen. Kein Port-Forwarding, kein öffentliches Radio. Die Testschleife ersetzt keine echte Rotation. Für die spätere Pilotfreigabe gilt der [Betriebsplan](BETRIEB.md).

Die Dienste laufen als getrennte Prozesse mit unprivilegierter UID. Debian Trixie liefert Icecast und Liquidsoap über die Paketverwaltung. Bei einem Basiswechsel sind MP3-Encoder, Skriptsyntax, Lizenzhinweise der installierten Pakete und die Audioprüfung erneut zu kontrollieren. Die Images werden lokal gebaut und nicht verteilt.

## Erster Nachweis

Am 21.12.2026 hat der [Ubuntu-Runner](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/50915698995/job/157171574219) fünf Tests bestanden und 7,99 Sekunden MP3 mit 440 und 660 Hz über die lokale Bindung dekodiert. Die Testcontainer wurden danach entfernt. Ein lokaler Windows-Hörtest und der Langzeittest sind offen.

## Lokales Dashboard

Im zweiten Terminal im Projektordner `python dashboard.py` ausführen. [Dashboard öffnen](http://127.0.0.1:18081/). Zum Beenden im Terminal Strg+C drücken. Das beendet nur das Dashboard. Die Quelle läuft eigenständig weiter.

Das Dashboard benötigt keine Icecast-Adminrechte. Es bindet ausschliesslich an 127.0.0.1, fragt alle fünf Sekunden den öffentlichen Status auf Port 18000 ab und reicht nur den Mount `/musicx.mp3` zum Vorhören durch. Der Link «Icecast Admin» führt separat zur geschützten Icecast-Seite. Kein Zugriff über das LAN und keine eigene Benutzerverwaltung. Keinen öffentlichen Proxy vorschalten.

«Verbindungen» schliesst das Vorhören und gegebenenfalls Prüfverbindungen ein. Bei «Vorhören» einige Sekunden auf den Browserpuffer warten. Pegel und Verlauf zeigen das lokale Vorhörsignal nach der Lautstärkeeinstellung. «Stoppen» trennt nur diesen Player. Bei fehlendem Plan bleibt die Pufferanzeige leer. Die Angabe zur Testschleife stammt aus der Konfiguration des Piloten.
