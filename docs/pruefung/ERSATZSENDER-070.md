# Ersatzsender im isolierten Testnetz

## Stand

Der Standalone-Sender wartet nach einem Verbindungsfehler 5, 10, 20, 40 und danach höchstens 60 Sekunden zwischen den Versuchen. Nach mindestens fünf Minuten im Sendeversuch beginnt die Folge wieder bei fünf Sekunden. Vor einer geplanten Titelgrenze öffnet er keine neue Verbindung. Das Verfahren steuert die Wiederverbindung des laufenden Prozesses. Es übernimmt keine Kontrolle über die Neustartregeln von Docker.

Der Test in tests/test_standby_model.py simuliert die Auswahl der Quelle durch eine zentrale Instanz. Diese Instanz ist noch nicht als Dienst vorhanden. Eine Sperrdatei im lokalen Volume schützt nur Prozesse mit demselben Volume. Sie koordiniert keine zwei Geräte.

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
