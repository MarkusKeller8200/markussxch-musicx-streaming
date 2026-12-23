# Lizenzen

Eigene Einschätzungen (Rechte am Code, Dienste, Vorlagen) gehören hierher; beim Neuerzeugen ersetzt `third_party.py --lizenzen` nur den markierten Block unten.

## Komponenten und Lizenzen

<!-- third-party:liste -->

Erzeugt aus `docs/third-party.json` mit `python3 .github/blueprint/third_party.py --lizenzen`. Die Spalte «Vermarkten» sagt, ob ein vermarktetes bzw. kostenpflichtiges Angebot die Komponente so einsetzen darf.

### Dieses Projekt

| Komponente                                                                          | Verwendung     | Lizenz           | Vermarkten |
| ----------------------------------------------------------------------------------- | -------------- | ---------------- | ---------- |
| [MusiCX Streaming](https://github.com/MarkusKeller8200/markussxch-musicx-streaming) | Dieses Projekt | GPL-3.0-or-later | ❔ offen   |

### Im Programm bzw. auf dem Server enthalten

| Komponente                                    | Verwendung                         | Lizenz                           | Vermarkten |
| --------------------------------------------- | ---------------------------------- | -------------------------------- | ---------- |
| [Liquidsoap](https://www.liquidsoap.info/)    | WAV-Schleife und MP3-Kodierung     | GPL-2.0-or-later                 | ❔ offen   |
| [Icecast](https://icecast.org/)               | Lokaler MP3-Mount                  | GPL-2.0                          | ❔ offen   |
| [Python 3](https://www.python.org/)           | Testsignal, Start und Abnahme      | PSF-2.0                          | ❔ offen   |
| [Debian Trixie slim](https://www.debian.org/) | Basisimage, separate Paketlizenzen | siehe /usr/share/doc/*/copyright | ❔ offen   |

### Bau, Tests und Entwicklung (nicht ausgeliefert)

| Komponente                    | Verwendung                    | Lizenz                                                          | Vermarkten |
| ----------------------------- | ----------------------------- | --------------------------------------------------------------- | ---------- |
| [FFmpeg](https://ffmpeg.org/) | MP3-Abnahmetest im Pilotimage | GPL-2.0-or-later (Debian-Build, abhängig von den Buildoptionen) | ❔ offen   |

### Externe Programme (von den Nutzer:innen installiert)

| Komponente                                          | Verwendung                   | Lizenz     | Vermarkten |
| --------------------------------------------------- | ---------------------------- | ---------- | ---------- |
| [Docker Compose](https://github.com/docker/compose) | Container starten und prüfen | Apache-2.0 | ❔ offen   |

**Noch zu klären (Vermarkten):** Liquidsoap, Icecast, Docker Compose, FFmpeg, Python 3, Debian Trixie slim

<!-- /third-party:liste -->
