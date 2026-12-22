# Projektstand – Archiv (MusiCX Streaming)

Ältere Einträge aus [PROJEKTSTAND.md](PROJEKTSTAND.md) und [UEBERGABE.md](UEBERGABE.md), neueste oben. Hierher
verschieben, wenn die aktuellen Dateien zu lang werden; nichts löschen.

## (noch keine Einträge)

## 21.–22.12.2026 · Historische Zwischenstände

Die jeweiligen offenen Punkte beschreiben den damaligen Stand. Massgeblich ist die [aktuelle Übergabe](UEBERGABE.md).

**22.12.2026 · Hörerseite #24–25** – [Player und iFrame](PLAYER.md) separat auf 18082. Lokaler Pilot. Keine öffentliche Adresse konfiguriert.

**22.12.2026 · Intelligente Übergänge #19–23** – [Smart-Modus](AUTO-DJ.md) mit optionalem TagStudioSX-Cache, lokaler Audioanalyse, Mixpunkten und Standardblende. Noch offen sind Langzeittest, Hörvergleich und Messung der tatsächlichen Phasenabweichung bei Musik.

**22.12.2026 · Auto-DJ 2** – [Radio](AUTO-DJ.md) mit laufender Ergänzung, Profilen, Pegelregelung und Anzeige vorhandener Cues (#14–18). Noch offen sind Langzeitbetrieb und ein Hörtest der Übergänge. Keine automatische Anpassung der Beatphase.

**22.12.2026 · Auto-DJ #13** – [Lokale Rotation](AUTO-DJ.md) mit vier Stunden Programm, Überblendung und Vorschau im Pilotbetrieb geprüft. Der rollierende 48-Stunden-Plan bleibt offen.

**21.12.2026 · Bibliothek #12** – [Lokaler MP3-Import](MUSIKBIBLIOTHEK.md), Filter und unabhängiges Vorhören im Browser geprüft. Keine automatische Freigabe für die Ausspielung. Sendeplan und Ersatzrotation bleiben separate Aufgaben (#9, #10).

**21.12.2026 · Dashboard #11** – Lokale Anzeige und Vorhören auf Port 18081 am laufenden Teststream geprüft. Start mit `python dashboard.py` gemäss [Anleitung](TESTSTREAM.md#lokales-dashboard). Die Anzeige ist lesend. Rollen und Sendersteuerung sind nicht Teil des Piloten.

**21.12.2026 · Architekturentscheid** – Interner Teststream mit Docker Compose, Liquidsoap und Icecast (#7). Start und Abnahme siehe [Teststream](TESTSTREAM.md). Nächste Schritte sind die lokale Planprüfung (#9) und der Test der Ersatzrotation (#10).

**21.12.2026 · GitHub Pages** – MusiCX Streaming erhält eine [Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/) mit Konzept, Beispielplan und Verweis auf MusiCX Core. Nur `site/` wird veröffentlicht. Der Workflow `pages` erzeugt zusätzlich `einstellungen.html`. Abnahme über Live-Seite und Konformitätsbericht #1.
