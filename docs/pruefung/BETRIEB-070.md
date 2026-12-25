# Betriebsprüfung für 0.7.0

## Controller und Sender

[#50](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/50) · [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197) · Aus dem Projektordner mit Python und FFmpeg ausführen.

```sh
python -m unittest discover -s tests -p test_sender_rejoin.py -v
```

Der Test verwendet zwei getrennte temporäre Datenordner und synthetische Prüftöne. Der Controller liefert zunächst nur den Plan. Erst die Auswahl am Sender erzeugt ein Ereignis. Während der simulierten Trennung dekodiert der Sender zwei Titel und den lokalen Ersatzton. Dann geht die erste Empfangsbestätigung verloren. Nach einem Neustart bestätigt der Controller jedes Ereignis genau einmal. Eine unvollständige Medienlieferung scheitert. Erst mit vollständiger Revision wechselt der Sender zur Titelgrenze zurück.

Lokal bestanden. Im Verlauf stehen vier unterschiedliche Ereignisse. Das belegt die Titelauswahl, nicht den Empfang am Lautsprecher. Für die Abnahme auf zwei Geräten den Arbeitsrechner tatsächlich abschalten und die MP3-Ausgabe vor und nach der Trennung messen.

### Netzwerkunterbruch im temporären Compose-Projekt

`python ci_standalone.py` erzeugt eine frische Testinstallation. Nur in dieser Umgebung trennt `ci_core_link.py` den laufenden Core vom internen Netz. Die Prüfung kontrolliert vorab Projektzuordnung und Netztyp. Während der Trennung muss ein einzelner Hörer über 41 Sekunden beide Testtöne und beide Titel empfangen. Eine Datenpause über zwei Sekunden, eine vollständig leise Prüfsekunde oder ein Dienstneustart lassen den Test scheitern.

Der Sender muss Ereignisse lokal vorhalten. Nach erneutem Anschluss prüft die Routine die Core-Verbindung und wartet höchstens 40 Sekunden auf die Leerung des Journals. Der getrennte Wiederanlauftest prüft die Eindeutigkeit der Ereignisse. Die physische Trennung von zwei Rechnern und das Abschalten des Arbeitsplatzes sind damit weiter offen.

## Sendermarke

[#200](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/200) · Zwei Testsender mit unterschiedlichen Namen prüfen. Der Test liest Player und Einbettung ohne externen Aufruf, fängt die Icecast-Anmeldung vor der Verbindung zum echten Server ab und liest die wiederhergestellte Konfiguration in einem neuen Python-Prozess.

```sh
python -m unittest discover -s tests -p test_station_restore.py -v
```

Lokal bestanden. Bei beiden Sendern blieben Name, Logo und Farbe erhalten. Das Dashboard behielt die Softwaremarke.

## Hilfeseiten und Meldungen

[#185](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/185) · [#186](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/186) · [#187](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/187) · [#188](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/188) · [#190](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/190)

```sh
python -m unittest discover -s tests -p test_mobile_help.py -v
```

Der schmale Browser-Test verwendet Chrome oder Chromium im PATH und ein frisches Profil. Er prüft Hilfetexte, Suche, Rückkehr, die Vorschau mit 7’000 Zeichen und die öffentliche Seite bei 360 Pixel Breite. Ein übersprungener Test ist kein Nachweis. Die Installation im Zielnetz zusätzlich bei unterbrochener Internetverbindung prüfen. Während der Wiedergabe die Hilfe öffnen und schliessen. Ton, Titel und aktive Ansicht müssen erhalten bleiben. Prüfe die Betreiberangaben separat für die konkrete Installation.


### Während der Wiedergabe

Automatischer Test der mobilen Hilfe mit laufendem Prüfton. Der Test vergleicht die Wiedergabezeit vor, während und nach der Suche sowie Titel und Ansicht. Mit `python -m unittest discover -s tests -p test_help_playback.py -v` ausführen. Der Test öffnet das Dashboard in einem frischen Chrome-Profil mit einem lokalen synthetischen Signal. Er prüft die Medienzeit und Unterbrechungen im Browser. Die Audioausgabe am Gerät bleibt stumm.
