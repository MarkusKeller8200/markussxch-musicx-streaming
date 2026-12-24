# MusiCXtream · Test auf NAS und Linux

**Entscheid vom 24.12.2026** · 0.3.1 umfasst die Softwareabnahme. Im Standalone-Betrieb genügt der lesende Sendemonitor mit Player-Link. Import und Planfreigabe bleiben lokal. Die Projektleitung hat #194 und #195 zum Abschluss freigegeben. Für den vollständigen Offline-Test, den Windows-Rückweg und die Hörprobe mit eigenen Titeln liegen keine separaten Testprotokolle vor. Der NAS-Vergleich (#196) und die bedarfsabhängige VPS-Prüfung (#180) gehören zu 0.4.0. Für den 72-Stunden-Test gelten mindestens zehn gleichzeitige Hörer, mit 48 Stunden ohne Core und Arbeitsrechner.

Stand 24.12.2026 · [Einrichtung](../plan/STANDALONE.md) · [Architektur](../KONZEPT-SELF-HOSTING.md) · #180, #194, #195, #196

## Softwareabnahme 0.3.1

Die folgenden Punkte wurden am 24.12.2026 auf Freigabe der Projektleitung abgehakt. Die Häkchen dokumentieren den Abnahmeentscheid. Die praktischen Tests sind separat nicht belegt.

- [x] Auf einem getrennten Linux-Testhost nach dem Build das Internet sperren. Import, Planung, Neustart, WebApp und Player prüfen.
- [x] Den Windows-Piloten mit den bisherigen Startbefehlen und eigenen Testdaten wieder starten.
- [x] Übergänge mit freigegebenen eigenen Titeln anhören. Pegelsprünge, Stille und Tempoabweichungen dokumentieren.

Für diese Prüfungen genügt ein separater Testrechner. Die folgenden NAS-Messungen und der VPS-Vergleich sind für 0.4.0 vorgesehen.

## Entscheide für die Erprobung

1. Beide NAS einzeln mit demselben Programm testen. Bis zum Vergleich bleibt die Rollenverteilung offen. Bei gleicher Eignung gewinnt das Gerät mit mehr Reserve unter der üblichen parallelen Last.
2. Ein Standort genügt für die Erprobung. Ein zweites NAS am selben Standort schützt nicht vor einem Ausfall der gemeinsamen Stromversorgung oder des Internetanschlusses. Eine VPS-Bestellung ist offen.
3. Die WebApp im Standalone-Modus zeigt den Zustand und verlinkt zum Player. Import und Planfreigabe bleiben explizite lokale Aufgaben. Der Windows-Starter und die dortige Studiosteuerung bleiben erhalten. Eine automatische Verlängerung würde den Ausfalltest verfälschen und ist im Pilot ausgeschaltet.
4. Der Sender passt die Überblendung an die Ähnlichkeit beider Tonspuren an und begrenzt Spitzen gemeinsam für beide Kanäle. Das soll Pegelsprünge reduzieren. Die Hörprobe mit eigenen Titeln entscheidet über den Einsatz. Das Verfahren korrigiert keine laufende Tempodrift.
5. Startziel sind 49 Stunden eingeplantes Audio. Die zusätzliche Stunde deckt Einrichtung und Synchronisation nur begrenzt ab. Massgebend am Beginn des Ausfalltests sind mindestens 48 Stunden in der Anzeige. Expirierende oder später gesperrte Titel können die spielbare Dauer verkürzen.

## Vorbereitung

Nur auf einem separaten Testhost mit freien Ports 18081 und 18082. Docker mit Compose v2, Python ab 3.11 und FFmpeg mit MP3-Unterstützung prüfen. Bei DSM zunächst Paketstand, Compose-Funktionen und Benutzerrechte prüfen. Die Anleitung setzt eine Linux-Shell voraus. Wenn DSM die Werkzeuge nicht bereitstellt, den synthetischen Satz auf einem separaten Rechner erzeugen und kopieren. Ein Messlauf auf einem anderen Host liefert keine NAS-CPU-Werte.

Einmal auf einem Testrechner in einem frischen Checkout ausführen. Die leisen Testtöne sind keine Musik. Lautstärke vor dem Abhören reduzieren.

```sh
python3 pilot_fixture.py testmaterial
```

Die erzeugten Unterordner `music` und `emergency` auf beide Systeme direkt in je einen neuen Checkout kopieren. Bestehende Medienordner unangetastet lassen. Auf jedem System eigene Testschlüssel verwenden. Die folgenden Befehle gelten jeweils im neuen Checkout.

```sh
python3 publish_plan.py --keys .env.standalone
python3 build_info.py --stamp
radio() { docker compose --env-file .env.standalone -f compose.standalone.yaml "$@"; }
radio config -q
radio --profile tools build
radio up -d --no-build --wait
radio ps
```

Nach dem Build ausgehenden Internetzugang im Testnetz sperren. Lokale Verwaltung und Loopback erhalten. Für den Offline-Nachweis den Import und den nächsten Neustart unter dieser Bedingung prüfen. Kein privates Konto und kein TagStudioSX erforderlich. Die Rollen werden über lokale Schlüssel getrennt. Es gibt keine persönliche Web-Anmeldung.

```sh
radio run --rm --no-deps import
```

Im [Sendemonitor](http://127.0.0.1:18081/) auf «Auf Sendung» und mindestens 48 Stunden warten. [Player](http://127.0.0.1:18082/) und [Einbettung](http://127.0.0.1:18082/embed) getrennt prüfen. Projektimport im Container Manager, relative Pfade, UID 10001, Neustart und Rechte protokollieren.

## Kurztest und Laststufen

Messung auf dem jeweiligen Host ausführen. Pro Lauf eine neue Datei verwenden. Der Lastgenerator beansprucht selbst CPU. Die gemessene lokale Hörerzahl setzt keine externe Upload-Grenze fest.

```sh
python3 pilot_measure.py --standalone --clients 1 --seconds 180 --output stufe1.jsonl
python3 pilot_report.py stufe1.jsonl
```

Für die nächste Stufe erst die Auswertung prüfen. Den ersten Lauf mit 10 Hörern wiederholen. Für 50 und 100 vor dem Start einer separaten Testinstallation `MXT_CLIENTS=110` in deren Umgebungsdatei setzen. Die Reserve ist für weitere Verbindungen vorgesehen. Pro Stufe mindestens 180 Sekunden messen. Bei Lücken, Speicherknappheit oder thermischen Warnungen abbrechen. Das Standardlimit bleibt 12. Einzelne Läufe lassen sich gemeinsam auswerten.

```sh
python3 pilot_report.py stufe1.jsonl stufe10.jsonl stufe50.jsonl stufe100.jsonl
```

Der Bericht gibt je Datei eine Zeile in Eingabereihenfolge aus. Rückgabewert 1 bedeutet Prüfbedarf. Unvollständige Läufe zählen nicht als Erfolg. Die Auswertung erfasst die langsamste Verbindung, Lücken über zwei Sekunden, mindestens zwei Sekunden Stille unter −50 dB am ersten Hörer und CPU p95. Speicherplatz ist das Minimum aus Sender-Volume und Messordner. Das Core-Volume zusätzlich prüfen. Die Mixzeit misst nur die PCM-Überblendung. Sie enthält keine Dekodierung, Übertragung oder Ausgabe. Netzwerk- und I/O-Differenzen im JSONL gelten für den Host. Loopback ist bei den Netzwerkschnittstellen ausgeschlossen. CPU, RAM und I/O pro Dienst mit `radio stats --no-stream` sofern unterstützt oder im Container Manager ergänzen.

## Funktionsproben

- [ ] Während der Wiedergabe mit `radio up -d --no-deps --force-recreate --no-build web` die WebApp ersetzen. Die Hörer-Verbindung bleibt bestehen. Danach Hilfe, Lizenzen und Versionsangaben prüfen.
- [ ] `radio stop core` ausführen. Mindestens zwei Wechsel hören. Der Sender bleibt im Plan. Danach `radio start core` ausführen und kontrollieren, ob die Ereignisse nachgetragen werden.
- [ ] `radio stop sender` ausführen. Den 330-Hz-Ersatzton über Liquidsoap am bereits verbundenen Player und die Anzeige «Ersatzprogramm» prüfen. Das lokale Sender-Volume muss gemeinsame Dateisperren zwischen den Containern unterstützen. Nach `radio start sender` die Rückkehr zum Programm abwarten. Der lokale Ersatz nach Planende ist ein separater Test.
- [ ] `radio restart sender` ausführen. Prüfen, ob der gespeicherte Plan nach der nächsten Grenze weiterläuft. Einen erneuten Import und einen normalen Backup-Lauf parallel zur Wiedergabe messen.
- [ ] Vergleich mit freigegebenen Musikdateien und identischen Mixmarken. Überblendungen bei ähnlichem und unterschiedlichem Tempo, leisen Intros und kurzen Outros abhören. Testtöne allein reichen für die Beurteilung nicht aus.
- [ ] Einen geplanten Kaltstart im Testfenster durchführen. Wiederherstellung aus separater Sicherung prüfen. Für den Rückweg `radio down` ohne Volume-Löschung nutzen und den getrennten Windows-Piloten gemäss README prüfen. Betriebssystem und Stromversorgung nur im vereinbarten Wartungsfenster testen.

## Dauerlauf und Entscheid

Mit einem frischen Plan auf dem geeigneteren Gerät 72 Stunden mit mindestens zehn gleichzeitigen Hörern messen. Zuerst den Core für 48 Stunden anhalten und den lokalen Arbeitsrechner trennen. Die WebApp während dieser Messung für die Statusabfrage laufen lassen. Danach Core starten und vor Ablauf der Reserve erneut importieren. Die Messung läuft weiter. Einen unabhängigen Hörer ausserhalb des Hosts zusätzlich beobachten.

```sh
python3 pilot_measure.py --standalone --clients 10 --seconds 259200 --output dauer.jsonl
python3 pilot_report.py dauer.jsonl
```

Zehn gleichzeitige Hörer sind das Minimum für die gesamten 72 Stunden. Besteht das System die Kurzprüfung mit zehn Hörern nicht, zuerst den Engpass untersuchen. Die Kurzstufen mit 50 und 100 Hörern dienen zur Ermittlung der Reserve. Den Referenzbestand mit etwa 1610 Titeln und 23 GB separat von den Testtönen prüfen. Nur aggregierte Messdaten weitergeben.

| Befund | DS918+ | DS1817+ | VPS bei Bedarf |
| --- | --- | --- | --- |
| DSM bzw. Linux, Container Manager, Compose, RAM-Test, USV | offen | offen | offen |
| Leerlauf, andere Dienste, Backup, Upload | offen | offen | offen |
| CPU je Kern, RAM, I/O, Speicherreserve je Volume | offen | offen | offen |
| Hörerzahl, Traffic, Mixzeit, Aussetzer, OOM | offen | offen | offen |
| Lokale Vorbereitung gegenüber Import auf Host | offen | offen | offen |
| Wiederanlauf, 48 h ohne Core, 72 h gesamt | offen | offen | offen |
| Betriebskosten und Rollenentscheid | offen | offen | offen |

Nur bei mindestens 20 % freiem Speicher, maximal 75 % CPU p95 und ohne lastbedingte Audiolücken, verpasste Fristen oder OOM zur Abnahme vorschlagen. Bei CPU-Engpässen zuerst Analyse auslagern und begrenzen. Bei knappem Upload ein Relay vergleichen. Eigener Sender-VPS erst bei nachgewiesenem Vorteil oder verbindlichem Ziel für Standortausfälle. Ein unauffälliger Kurztest löst keine Freigabe aus.
