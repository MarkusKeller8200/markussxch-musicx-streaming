# Ersatzsender im isolierten Testnetz

## Stand

Der Standalone-Sender wartet nach einem Verbindungsfehler 5, 10, 20, 40 und danach höchstens 60 Sekunden zwischen den Versuchen. Nach mindestens fünf Minuten im Sendeversuch beginnt die Folge wieder bei fünf Sekunden. Vor einer geplanten Titelgrenze öffnet er keine neue Verbindung. Das Verfahren steuert die Wiederverbindung des laufenden Prozesses. Es übernimmt keine Kontrolle über die Neustartregeln von Docker.

Der Test in tests/test_standby_model.py simuliert die Auswahl der Quelle durch eine zentrale Instanz. Diese Instanz ist noch nicht als Dienst vorhanden. Eine Sperrdatei im lokalen Volume schützt nur Prozesse mit demselben Volume. Sie koordiniert keine zwei Geräte.

## Automatischer Test auf einem Docker-Host

Im temporären Compose-Projekt von `python ci_standalone.py` entscheidet der Testablauf, welcher Sender den gemeinsamen Icecast-Mount /musicx.mp3 belegen darf. Er prüft den gestoppten Hauptcontainer und die bestätigte Liquidsoap-Reserve. Bei unklarem Zustand bricht der Versuch ab. Erst danach startet ein separater, kurzlebiger Sender mit zwei lokalen Titeln aus einem eigenen Plan. Er synchronisiert sich nicht mit dem Controller und verwendet ein eigenes temporäres Datenverzeichnis. Vor dem Neustart der Hauptquelle muss der Ersatzprozess beendet sein.

Zwei unabhängige HTTP-Verbindungen über den Player müssen nacheinander Reserve (330 Hz), Ersatzplan (880 und 990 Hz) und Hauptprogramm (440 oder 660 Hz) empfangen. Der Test dekodiert die MP3-Daten im Speicher. Er meldet je Verbindung die Zahl erneuter Verbindungsaufbauten, den grössten Abstand zwischen zwei 4096-Byte-Blöcken und die längste zusammenhängende leise Stelle in 20-ms-Schritten unter rund −50 dBFS. Bei 192 kbit/s entspricht ein Block etwa 171 ms. Die Zeit bis zur Rückmeldung der Hauptquelle wird zusätzlich ab Startauftrag gemessen.

Die Messung beginnt während der Liquidsoap-Reserve. Die Empfangszeiten beschreiben den Testclient vor dem Audiopuffer. Ein gemeinsamer Icecast-Ausfall unterbricht beide Quellen. Ein Ausfall des Standorts kann zusätzlich beide Hosts und die Internetverbindung treffen. Dafür ist ein unabhängiger Standort mit separat erreichbarem Endpunkt zu prüfen. Dieser Versuch richtet keinen automatischen Wechsel im produktiven Sender ein.

## Voraussetzung

Nutze zwei getrennte Testgeräte mit eigenem gültigem Sendeplan und lokaler Reserve sowie einen getrennten gemeinsamen Icecast-Endpunkt. Verwende ausschliesslich Testmaterial. Lasse den produktiven Stream und die laufenden Messungen unverändert. Prüfe vor dem Versuch pro Gerät zusätzlich Planrevision, Ablaufzeiten und lokalen Vorrat. Beide Player bleiben auf derselben Testadresse /musicx.mp3.

## Prüffolge

1. Starte nur die Hauptquelle und prüfe die Titelwechsel an zwei Testplayern. Protokolliere die Uhrzeiten auf synchronisierten Geräten.
2. Unterbrich nur die Verbindung zum Controller. Solange der Sender aus seinem Vorrat spielt, bleibt er die einzige Quelle. Dokumentiere den Pufferverlauf und den Übergang zur Reserve in einem verkürzten Testplan.
3. Stoppe im Testnetz die Hauptquelle. Prüfe am gemeinsamen Endpunkt, ob die alte Sitzung wirklich beendet ist. Ein fehlender Herzschlag allein genügt nicht. Bei unklarer Trennung keine automatische Übernahme. Sperre zuerst den Weg der alten Quelle zum Endpunkt, kontrolliere die Trennung und bestätige manuell.
4. Lasse den Ersatzsender erst nach bestätigter Trennung und mit gültigem Plan zu. Der Endpunkt muss veraltete Freigaben ablehnen. Prüfe, ob beide Player selbständig weiterlaufen. Erfasse den letzten hörbaren Ton, die bestätigte Trennung, den ersten Ersatzton und allfällige manuelle Eingriffe.
5. Bereite die Hauptquelle ohne Sendefreigabe vor. Prüfe die neue Planrevision und den letzten Titel. Beende zur Titelgrenze die Ersatzquelle, entziehe ihre Freigabe und prüfe den freien Endpunkt vor dem Wechsel. Kontrolliere, dass kein verspäteter Auftrag die neue Sitzung beendet.
6. Prüfe getrennt den Ausfall des gemeinsamen Endpunkts und den gesamten Standortausfall. Zwei Sender am selben Standort decken keine gemeinsame Strom- oder Internetstörung ab. Bei fehlendem Endpunkt darf kein Gerät selbständig eine neue Zuständigkeit annehmen.

## Abnahmeprotokoll

Pro Fall die Geräte, Versionen, Planrevision, aktive Quelle, UTC-Zeitpunkte, Dauer ohne Ton pro Player, Zahl der Wiederverbindungen und manuelle Eingriffe festhalten. Nur mit genau einer bestätigten aktiven Quelle, gültigem Programm und nachvollziehbarer Rückkehr abnehmen. Offene Messungen bleiben ohne Ergebnis.

## Messung vom 26.12.2026

Im [isolierten Docker-Test](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/actions/runs/51861975442/job/160338904559) von #236 erkannten beide HTTP-Clients Reserve, beide Ersatztitel und die Rückkehr zum Hauptsender. Je Client gab es 0 Wiederverbindungen, maximal 274 ms zwischen Datenblöcken und höchstens 40 ms leises Signal. Die Hauptquelle war nach 2,68 s wieder sichtbar. Das ist die Rückkehrzeit im Status, keine gemessene Sendepause. Der gemeinsame Endpunkt bleibt ein einzelner Ausfallpunkt. Bei Standortausfall fallen beide lokalen Sender aus. Der Versuch auf einem Host belegt keine Standortredundanz.
