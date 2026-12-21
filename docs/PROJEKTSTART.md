# Projektstart – MusiCX Streaming

Stand: 2026-12-21 · Status: **BESTÄTIGT** durch Markus Keller für den internen Teststream (#7).

Steckbrief aus der Start-Checkliste (`start.py --ziel …` im GitHub-Blueprint). Er ist die Grundlage für das Grundgerüst
und für die Konfiguration in `.github/blueprint.toml`. Änderungen hier festhalten und `start.py` erneut ausführen.

## Ziel

Spielt das Radioprogramm von MusiCX mit lokalem 48-Stunden-Puffer und autonomer Ersatzrotation für Hörerinnen und Hörer aus.

**Nichtziele:**

- Musikbibliothek bearbeiten

## Datenschutz

- Zielgruppe: Privatpersonen
- Anwendbares Recht: DSG
- Daten: Personendaten · Schutzbedarf: **intern**

Die Zuordnung ist eine Arbeitshilfe, keine Rechtsberatung; bei öffentlichen Organen die zuständige
Datenschutzstelle einbeziehen (z. B. Vorabkontrolle bzw. Datenschutz-Folgenabschätzung).

## Antworten

| Frage                                                                     | Antwort                                                                                                                      |
| ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Wie heisst das Projekt (voller Name)?                                     | MusiCX Streaming                                                                                                             |
| Was soll das Projekt leisten, und für wen? (ein bis zwei Sätze)           | Spielt das Radioprogramm von MusiCX mit lokalem 48-Stunden-Puffer und autonomer Ersatzrotation für Hörerinnen und Hörer aus. |
| Was gehört ausdrücklich nicht dazu (Nichtziele)?                          | Musikbibliothek bearbeiten                                                                                                   |
| Welcher Kurzname soll in den Release-Titeln stehen?                       | MusiCX Streaming                                                                                                             |
| Ist es eine Web-Anwendung, eine Desktop-Anwendung oder beides?            | web                                                                                                                          |
| Wer nutzt die Anwendung?                                                  | Privatpersonen                                                                                                               |
| Ist das Repository neu oder gibt es es schon?                             | bestehend                                                                                                                    |
| Wer gibt Issues und Releases frei (Rolle genügt)?                         | Projektverantwortliche:r                                                                                                     |
| Arbeitest du allein oder im Team?                                         | allein                                                                                                                       |
| Ist das Repository öffentlich oder privat?                                | öffentlich                                                                                                                   |
| Unter welcher Lizenz steht der Code?                                      | GPL-3.0-or-later                                                                                                             |
| Auf wen lautet die Lizenz?                                                | Markus Keller                                                                                                                |
| Über welches Konto kann man das Projekt mit GitHub Sponsors unterstützen? | MarkusKeller8200                                                                                                             |
| Und über welchen Namen bei Ko-fi?                                         | markussxch                                                                                                                   |
| In welchen Programmiersprachen wird entwickelt?                           | Python 3, Liquidsoap                                                                                                    |
| Welcher Grundsatz gilt für Abhängigkeiten?                                | geprüfte Pakete                                                                                                              |
| Wo läuft die Web-Anwendung?                                               | eigener Server / VPS                                                                                                         |
| Wie kommt die Anwendung zu den Nutzer:innen?                              | Server                                                                                                                       |
| Welches Framework bzw. welche Grundlage?                                  | Docker Compose, Liquidsoap, Icecast                                                                                     |
| Braucht es getrennte Umgebungen für Entwicklung, Test und Produktion?     | entwicklung, test, produktion                                                                                                |
| Welche Daten verarbeitet die Anwendung?                                   | Personendaten                                                                                                                |
| Welcher Schutzbedarf gilt für die Daten (Klassifizierung)?                | intern                                                                                                                       |
| Welche Anmeldungen und Zugänge braucht es?                                | externe Dienste (API)                                                                                                        |
| Welche Topics (Schlagwörter) kommen zu «About»? Mindestens drei.          | musicx, webradio, docker-compose, liquidsoap, icecast                                                                             |
| Welche Website steht bei «About»?                                         | GitHub Pages                                                                                                                  |
| In welchen Sprachen wird die Oberfläche ausgeliefert?                     | de-CH                                                                                                                        |
| Gibt es Plugins oder Module mit eigener Version?                          | nein                                                                                                                         |
| Mit welchem Befehl laufen alle Prüfungen?                                 | python -m unittest discover -s tests                                                                                                        |
| Gibt es schon einen Workflow, der alle Prüfungen ausführt (eigene CI)?    | nein                                                                                                                         |
| Legt ein eigener Workflow Tag und Release an?                             | nein                                                                                                                         |
| In welcher Datei steht die Versionsnummer?                                | VERSION                                                                                                                      |
| Mit welcher Version startet das Projekt?                                  | 0.1.0                                                                                                                        |
| Mit welchen KI-Agenten wird gearbeitet?                                   | Claude                                                                                                                       |
| Wie heisst der erste Meilenstein?                                         | 0.1.0                                                                                                                        |
| Übergabe und Projektstand auch als Kopie im Claude-Projekt führen?        | nein                                                                                                                         |
| Welche ersten Funktionen gehören in diesen Meilenstein?                   | Teststream mit synthetischem Audio                                                                                |

## Grundgerüst

- Docker Compose mit Liquidsoap und Icecast, Python für Start und Prüfung
- Lokaler Test in `pilot/`, automatische Prüfungen in `tests/`, Anleitung in [TESTSTREAM.md](TESTSTREAM.md)
- Keine Freigabe für VPS, öffentliche Ausspielung, Tags oder Releases

## Erster Meilenstein 0.1.0

- [ ] #7 Internen Teststream bereitstellen und dekodiertes Audio prüfen

## Folgearbeiten

- [ ] #9 Sendeplan lokal prüfen
- [ ] #10 Ersatzrotation testen
