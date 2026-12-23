# MusiCX Streaming – Ausspielung und Kapazität

Entwurf 0.1 vom 21.12.2026 · Planungswerte, keine Messung eines laufenden Servers.

## Aufbau

**Ergänzung 23.12.2026.** Der [Self-Hosting- und NAS-Pilot](KONZEPT-SELF-HOSTING.md) hat Vorrang. Das folgende Budget für einen VPS mit 4 vCPU, 4 GB RAM und 80 GB dient als Vergleich. Eine Bestellung ist offen. Am 21.12.2026 wurde die eigenständige Ausspielung mit Liquidsoap und Icecast unter Docker Compose beschlossen. AzuraCast bleibt ein Vergleichssystem. Ein lokaler Dienst übernimmt die [Programmübergabe](SCHNITTSTELLEN.md).

| Komponente | Verantwortung |
| --- | --- |
| Lokaler Dienst | Pläne abrufen, fehlende Medien laden, Prüfsummen und Laufzeiten kontrollieren, Ereignisse puffern |
| MusiCX Streaming (geplant) | Lokale Medien, Freigaben und Ersatzrotation verwalten |
| Liquidsoap | Sendereihenfolge abspielen, Übergänge und Ersatzquelle steuern |
| Icecast | Audiostream an Hörende verteilen |

Der [erste interne Test](TESTSTREAM.md) spielt zwei synthetische Töne als lokale Schleife ab. Der [isolierte Test](BETRIEB.md) prüft die Übergabe aus der [Programmplanung](CORE.md) und den Ersatzbetrieb getrennt vom laufenden Sender. Nur eine Komponente darf den jeweils nächsten Titel auswählen. Im Normalbetrieb gilt die Core-Reihenfolge, im Ersatzbetrieb ausschliesslich die lokale Rotation.

## Speicherbudget

Dezimale GB. Die tatsächliche nutzbare Kapazität des Dateisystems vor dem Import messen.

| Bereich | GB | Inhalt |
| --- | ---: | --- |
| Betriebssystem | 8 | System und Updates |
| Container und Ausspielung | 10 | Laufzeit und Images |
| Datenbank | 3 | Katalog, Indizes, Ereignisse |
| Logs | 3 | Begrenzte Aufbewahrung und Rotation |
| Musik | 30 | 21 GB Bestand inklusive Cover und 9 GB Wachstum |
| Wort und Jingles | 5 | Moderation und zeitgebundene Beiträge |
| Vorproduktionen | 5 | Fertige Sendungen und Übergänge |
| Reserve | 16 | Freier Platz für Betrieb und temporäre Dateien |
| **Gesamt** | **80** | **40 GB für Medien** |

Bei 10,5 MB pro Titel bleiben rechnerisch rund 857 zusätzliche Tracks. Ab 2’500 Titeln die reale Belegung neu bewerten. Vorschaubilder, Cache, temporäre Kopien und Container-Updates in der Messung berücksichtigen. Uploads zurückstellen, wenn sie die Reserve unterschreiten würden. Für Backups ein separates Ziel vorsehen.

## Warum der 48-Stunden-Puffer lokal funktioniert

Der Plan verweist auf bereits vorhandene Medienversionen. Derselbe Track kann in mehreren Planrevisionen stehen und belegt nur einmal Platz. Die freigegebene Musiksammlung dient zugleich als Ersatzbibliothek.

48 Stunden durchgehend gerendertes MP3 mit 320 kbit/s ergäben 6,912 GB. Das überschreitet die 5 GB für Vorproduktionen. Deshalb nur einzelne Beiträge oder besondere Übergänge rendern. Die Planung berechnet die verbleibende lückenlose Laufzeit aus lokal geprüften Dateien abzüglich Überblendungen. Ein fehlender Titel unterbricht die garantierte Abdeckung.

## Pilotmessung

Mit einem Stream starten. Als spätere Varianten 192 und 320 kbit/s MP3 sowie 96 kbit/s AAC evaluieren. Eine erneute MP3-Kodierung kann auch bei gleicher Bitrate Qualität kosten. CPU, RAM, Aussetzer, Lautstärke und ausgehenden Verkehr pro Variante messen. 100 gleichzeitige Hörer bei 320 kbit/s benötigen rund 32 Mbit/s zuzüglich Protokollaufwand.

Der lokale Ersatzbetrieb deckt einen Core-Ausfall ab. Bei Ausfall des VPS oder seines Internetzugangs fällt auch der Stream aus. Für höhere Verfügbarkeit wäre ein zweiter Ausspielstandort separat zu planen.

Weiter zum [Betriebsplan](BETRIEB.md).
