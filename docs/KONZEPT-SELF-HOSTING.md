# MusiCXtream auf einem Server, auf NAS und mit externem Relay

**Entscheid vom 24.12.2026** · 0.3.1 umfasst die Softwareabnahme. Im Standalone-Betrieb genügt der lesende Sendemonitor mit Player-Link. Import und Planfreigabe bleiben lokal. Die Projektleitung hat #194 und #195 zum Abschluss freigegeben. Für den vollständigen Offline-Test, den Windows-Rückweg und die Hörprobe mit eigenen Titeln liegen keine separaten Testprotokolle vor. Der NAS-Vergleich (#196) und die bedarfsabhängige VPS-Prüfung (#180) gehören zu 0.4.0. Für den 72-Stunden-Test gelten mindestens zehn gleichzeitige Hörer, mit 48 Stunden ohne Core und Arbeitsrechner.

Stand 24.12.2026 · Entwurf für 0.3.1 und Folgeversionen · [#177](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/177)

**Planung.** Zuerst eine unabhängige Installation auf einem Gerät nachweisen. Danach zwei wenig ausgelastete NAS am selben Standort vergleichen und getrennte Rollen testen. Über einen VPS erst nach den Messungen entscheiden. Dieser Entwurf ersetzt die Annahme in [Ausspielung und Kapazität](KONZEPT.md), dass der erste Pilot einen VPS benötigt. Er gibt weder eine Bestellung noch eine öffentliche Freischaltung frei.

## Ausgangslage und Ziel

**Ist.** [Compose](../compose.yaml) startet Icecast und Liquidsoap. Der [adaptive Modus](../compose.adaptive.yaml) nutzt weitere Prozesse auf dem Host. Der [Encoder](../test_channel.py) sendet MP3 mit 192 kbit/s. Die [Pilotkonfiguration](../pilot/start.py) begrenzt Icecast auf zwölf Clientverbindungen. Das ist keine gemessene Kapazitätsgrenze. [Windows-Messungen](BETRIEB.md) ersetzen keinen NAS-Test.

**Ziel.** Eine fremde Person kann das GPL-3.0-Projekt mit öffentlichem Quellcode, lokalem Konto und eigener Musik betreiben. Nach Erstinstallation mit lokal bereitgestellten Images funktionieren Import, Grundanalyse, Planung, Wiedergabe, Administration und Wiederherstellung ohne Internet. Keine Registrierung beim Hersteller, verpflichtende Telemetrie, private Registry, festen Betreiberadressen, kostenpflichtigen Dienste oder Pflichtverbindung zu TagStudioSX. Optionale OIDC-Anmeldung, externe Überwachung und Integrationen müssen abschaltbar sein. Eigene Sendernamen, Farben und Logos erscheinen in Player und Metadaten. Softwareinformationen und Administration führen MusiCXtream und MarKusSX.

## Rollen und Datenfluss

Rollen sind Aufgaben und können denselben Host nutzen. Standalone bündelt alle zum Senden nötigen Funktionen. Worker, zweites NAS und Relay sind optional.

| Rolle | Daten und Verantwortung | Kandidat im Pilot |
| --- | --- | --- |
| Controller | WebApp, lokale Konten, API, Katalog, Datenbank, Auto-DJ-Auswahl, Freigabe der Pläne | DS1817+ |
| Streaming Node | Geprüfte lokale Medien, Plan, Übergänge, Encoder, Liquidsoap, Icecast und Ersatzrotation | DS918+ |
| Worker | BPM, Tonart, Beatgrid, Cues, Gesangsanalyse, KI und vorproduzierte Übergänge | Lokaler PC, nach Übertragung abschaltbar |
| Relay | Einen Audiostream annehmen, öffentlich verteilen und bei Bedarf ein eigenes Notprogramm senden | Externer VPS bei Bedarf |

```mermaid
flowchart LR
  W[Worker] -->|Ergebnisse| C[Controller]
  C -->|Freigabe und Medien| S[Lokaler Sendepuffer]
  S --> M[Mixer und Encoder]
  E[Ersatzrotation] --> M
  M --> I[Icecast]
  I --> L[LAN-Player]
  I -.->|Eine ausgehende Einspeisung| R[Optionales Relay]
  N[Notprogramm am Relay] --> R
  R --> P[Öffentliche Player]
```

**Schnittstelle.** [API v1](SCHNITTSTELLEN.md) nach [#178](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/178) mit getrennten Rechten für Verwaltung, Sender, Worker und Hörer. Controller bestimmt im Normalbetrieb die Reihenfolge. Sender fordert nur fehlende Versionen an. Übertragungen begrenzen und nach Abbruch fortsetzen. Vor Übernahme freien Platz, Kennung, Prüfsumme, Dauer, Cues und Revision prüfen. Erst die vollständige Revision atomar aktivieren. Originale und manuelle Korrekturen schützen. Bei Rückkehr Ereignisse idempotent nachliefern. Kein laufender Zugriff auf Core-Datenbank, PC oder Netzwerkfreigabe zum Abspielen.

**Vorrat.** 48 Stunden ab jetzt aus lückenlos vorhandenen Titeln abzüglich Überblendungen berechnen. Wiederholte Medien nur einmal speichern. Bei einer Lücke endet die gesicherte Reichweite. Letzten gültigen Plan behalten und bei dessen Ende lokal rotieren. Bei Rückkehr keine überholten Einspielungen nachholen. [#179](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/179) prüft die Logik, [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197) die reale Trennung.

**Mixer.** Live Mix berechnet Übergänge beim Senden. Prepared Mix verwendet lokal erzeugte Blenden. Hybrid Mix kombiniert vorberechnete Bereiche mit dynamischen Anpassungen. Emergency verwendet einfache Übergänge mit lokaler Ersatzmusik. Vorproduktionen nur bei passender Medien- und Cue-Version übernehmen. Bei fehlendem Worker oder verpasster Frist rechtzeitig vereinfachen. Keine doppelte Überblendung.

## Installation und Betrieb

**Empfehlung.** Docker Engine mit Compose auf Linux, Synology Container Manager als zweiter Installationsweg. Windows-Pilot als Rückweg erhalten. Zuerst x86-64 prüfen. ARM64, QNAP, Unraid und TrueNAS sind mögliche spätere Testziele ohne Kompatibilitätszusage.

1. Öffentliche, signierte Versionsimages aus GHCR oder lokalen Build bereitstellen. Version und Digest festhalten. Compose-Beispiel, Konfigurationsvorlage, lokaler Erststart und Offline-Import gehören ins öffentliche Repo.
2. Assistent für Sprache, lokales Administratorkonto, Betriebsrolle, Sender, Musikordner, Datenhaltung, Qualität und Auto-DJ. Datenbankwahl nach Tests, etwa SQLite für einen einzelnen schreibenden Dienst oder PostgreSQL beim Controller. Keine gemeinsam geöffnete SQLite-Datei über NAS-Freigaben.
3. Medien nur lesend einbinden. Zustand, Datenbank, Puffer, Ersatzmusik und Konfiguration persistent halten. Temporäre Dateien und Logs begrenzen. Audio hat Vorrang vor Import und Analyse. CPU- und RAM-Limits unter Last messen.
4. Infrastruktur, App und Radio unabhängig aktualisieren. Vorher Sicherung, Datenbankschema und Rückweg prüfen. Nach dem Wechsel Audio von aussen dekodieren. Bei Fehlern passende Programm- und Datenversion wiederherstellen. Radio-Updates mit Wartungsfenster oder geprüfter Übergabe.
5. Im LAN beginnen. Studio, DSM, Docker-Verwaltung und Datenbank bleiben privat. Öffentlich nur freigegebener Player und HTTPS-Stream über geeigneten Proxy. Einspeisung authentifizieren und verschlüsseln. Lokale Backups um verschlüsselte Kopie ausserhalb des Standorts ergänzen und isoliert zurückspielen.

**Optionales Betreiberbeispiel.** Analog zu Glossary und Registry baut die CI Images. Ein getrenntes Betriebsrepository verwaltet Compose-Stacks, Umgebungen und Freigaben. Möglich sind Ubuntu Server 26.04 LTS, Caddy, Komodo mit Periphery, Headscale mit Tailscale-Client, Uptime Kuma, Beszel, Vector und VictoriaLogs, ntfy und Restic mit Swiss Backup. Geheimnisse getrennt mit SOPS und age verwalten. Kein zweites Verwaltungsportal erforderlich. Nur Testdaten in Entwicklung und Test. Ohne Wächter, VPN oder Deployment-Dienst läuft Audio lokal weiter. Private Konfigurationen und Schlüssel bleiben ausserhalb dieses Repos.

## NAS-Pilot und Abnahmekriterien

| Testgerät | Ausstattung laut Pilotaufnahme | Vorab prüfen |
| --- | --- | --- |
| DS918+ | Celeron J3455, 4 Kerne, 16 GB erkannt, DSM 7.2.1 | 16 GB über der offiziellen 8-GB-Spezifikation. Speicherdiagnose und Stabilität unter Last prüfen. |
| DS1817+ | Atom C2538, 4 Kerne, 16 GB, DSM 7.3.1 | Gleichzeitige Speicheraufträge, Backups und Auslastung je Kern prüfen. |

**Offen.** Container-Manager-Version und Installation, DSM-Patchstand, freier Platz, Datenträger, aktuelle Grundlast, Standort der Originale, realer Upload, USV und Wiederanlauf nach Stromausfall. Keine Gerätekennungen in Messprotokollen. Gleicher Standort bedeutet gemeinsames Strom- und Internetrisiko.

1. Auf beiden Geräten denselben Testplan, dieselben Mixmarken und denselben Encoder verwenden. Leerlauf, Stream, Dashboard, Planwechsel, Synchronisation, paralleles Backup und Auslagerung an den PC vergleichen. Die Rollenverteilung bleibt bis zur Messung offen.
2. Über einen isolierten Testausgang 1, 10, 50 und 100 Clients simulieren. 250 und 500 erst nach Anhebung des Testlimits und ausreichender Reserve. CPU je Kern und Dienst, RAM, I/O, Speicher, Renderfristen, Puffer, Stille, Unterbrüche und Netzlast protokollieren.
3. **Abnahmevorschlag:** 72 Stunden mit mindestens zehn gleichzeitigen Hörern, davon 48 Stunden ohne Core und Arbeitsrechner. Keine lastbedingten Audiolücken, verpassten Mixfristen oder Speicherabbrüche. Mindestens 20 % Speicherplatz frei und im 95. Perzentil höchstens 75 % CPU-Last. Spitzen und einzelne ausgelastete Kerne gesondert bewerten.
4. Controller und PC abschalten. Den Nachweis von 48 Stunden autonomem Programm getrennt vom verkürzten Test der Ersatzrotation führen. Neustart aus lokalem Zustand, defekte Übertragung und Wiederkehr prüfen. Bei Engpässen zuerst Vorberechnung und Prioritäten anpassen.

| Störung | Erwartetes Verhalten und Grenze |
| --- | --- |
| Worker, API, Controller oder Datenbank fällt aus | Sender nutzt seinen geprüften Vorrat und danach Ersatzmusik. |
| Mixer fällt aus | Unabhängige Ersatzquelle über Liquidsoap testen. Bei Icecast-Neustart Wiederverbindung messen. |
| Sender fällt aus | Ohne Ersatzsender Unterbruch. Optionaler Standby auf dem Controller mit eigenem Plan und stabilem Endpunkt. Nur eine aktive Quelle zulassen. Bei unklarer Netztrennung manuelle Übernahme. |
| Strom oder Internet am Standort fällt aus | Zwei lokale NAS schützen öffentliche Hörer hier nicht. Ein externes Relay benötigt eigene Ersatzmusik. Für das reguläre Programm braucht der externe Sender einen synchronisierten Vorrat. |

## Entscheidung über einen VPS

**Planungswerte vom 23.12.2026, keine Bestellung.** Die bisherige Referenz 4 vCPU, 4 GB RAM und 80 GB bleibt ein kleines Vergleichsprofil. Bibliothek rund 23 GB, separate Sendekopie rund 8 GB, zusätzlich System, Images, Daten, Vorproduktion, Logs und Reserve. Belegung je Host messen. Bei gemeinsamer Medienablage Dateien nicht doppelt zählen.

| Vergleich aus den Angeboten | Ressourcen | Kosten und Grenze |
| --- | --- | --- |
| Infomaniak VPS Lite | 4 vCPU, 8 GB RAM, 160 GB | CHF 18 pro Monat bei Jahresbindung, 500 Mbit/s, unbegrenztes Volumen, keine garantierte SLA. |
| Hostinger KVM 4 | 4 vCPU, 16 GB RAM, 200 GB NVMe | EUR 10.99 pro Monat für 24 Monate, danach EUR 27.99 laut Angebot. 16 TB pro Monat, danach Drosselung. |

30 Tage Dauerbetrieb ohne Protokollaufwand, dezimale Einheiten. Volumen in GB = kbit/s × 86’400 × 30 ÷ 8’000’000. Mittlere Hörerzahl bestimmt das Volumen, gleichzeitige Spitze bestimmt die nötige Datenrate.

| MP3 | Pro dauerhaftem Hörer | 100 Hörer im Mittel | 100 gleichzeitig mit 20 % Zuschlag |
| --- | ---: | ---: | ---: |
| 192 kbit/s | 62.208 GB | 6.2208 TB | 23.04 Mbit/s |
| 320 kbit/s | 103.68 GB | 10.368 TB | 38.4 Mbit/s |

**Entscheidungsregel.** Für LAN-Nutzung ohne VPS beginnen. Bei knappem Upload oder öffentlicher Verteilung ein Relay prüfen. Eine Einspeisung mit 192 kbit/s benötigt mit 20 % Zuschlag rund 0.23 Mbit/s, zuzüglich Synchronisation. Für Standortunabhängigkeit einen autonomen VPS mit Vorrat bevorzugen. Zuerst alle Rollen auf einem VPS testen. Ein dedizierter zweiter Server braucht einen gemessenen Vorteil oder ein ausdrückliches Verfügbarkeitsziel. Tarif, zulässige Nutzung und Kapazität vor Beschaffung bestätigen.

## Umsetzung und Nachweise

Bestehende Grundlagen: [#177](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/177), [#178](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/178), [#179](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/179), [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180), [#181](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/181), [#182](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/182). Ergänzend Dauertest [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67), Monitoring [#87](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/87), Stille und Wiederanlauf [#48](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/48)/[#49](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/49), Administration [#95](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/95), Dauerbetrieb [#61](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/61), HTTPS [#62](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/62), Zugriffsschutz [#65](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/65), Restore [#66](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/66) und Hilfe [#185](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/185).

| Ziel | Prüfauftrag |
| --- | --- |
| [0.3.1](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/14) | [#194](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/194) Unabhängigen Betrieb ohne private Dienste und ohne TagStudioSX prüfen |
| [0.3.1](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/14) | [#195](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/195) Standalone mit Docker Compose vollständig auf einem Linux-Host starten |
| [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) | [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196) Synology-Pilot mit Container Manager auf zwei NAS vergleichen |
| [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) | [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180) VPS-Bedarf nach den NAS-Messungen beurteilen |
| [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) | [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197) Getrennten Controller und autonomen Sender auf zwei Hosts erproben |
| [0.4.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/6) | [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) Live-Mix, vorberechnete und hybride Übergänge auf schwacher Hardware vergleichen |
| [0.7.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/9) | [#199](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/199) Ersatzsender mit gemeinsamem Endpunkt und geregelter Rückkehr erproben |
| [0.7.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/9) | [#200](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/200) Softwaremarke und konfigurierbare Sendermarke trennen |
| [0.10.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13) | [#201](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/201) Öffentliche versionierte Container-Images für Self-Hosting bereitstellen |
| [0.10.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13) | [#202](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/202) Einrichtungsassistent und unabhängige Installationsanleitung erstellen |
| [0.10.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13) | [#203](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/203) Getrennte Updates mit Sicherung, Audioprüfung und Rollback absichern |
| [0.10.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13) | [#204](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/204) Optionales öffentliches Relay mit lokalem Notprogramm testen |
| [0.10.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13) | [#205](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/205) Icecast-Verbindungslimit und Lastprofil für öffentliche Streams konfigurieren |
| [0.10.0](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13) | [#206](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/206) Betriebsschnittstellen für externe Verwaltung und Überwachung dokumentieren |

Die Meilensteine ordnen die Arbeit. Ein lokaler Prototyp darf vor dem öffentlichen Installationspaket getestet werden. Der vollständige Zwei-Host-Test benötigt die Synchronisation aus 0.4.0. Keine Freigabe zum Produktivbetrieb durch diese Planung.
