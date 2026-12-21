# Übergabe an einen neuen Chat – MusiCX Streaming

**22.12.2026 · Hörerseite #24–25** – [Player und iFrame](PLAYER.md) separat auf 18082. Lokaler Pilot. Keine öffentliche Adresse konfiguriert.

**22.12.2026 · Intelligente Übergänge #19–23** – [Smart-Modus](AUTO-DJ.md) mit optionalem TagStudioSX-Cache, lokaler Audioanalyse, Mixpunkten und Standardblende. Noch offen sind Langzeittest, Hörvergleich und Messung der tatsächlichen Phasenabweichung bei Musik.

**22.12.2026 · Auto-DJ 2** – [Radio](AUTO-DJ.md) mit laufender Ergänzung, Profilen, Pegelregelung und Anzeige vorhandener Cues (#14–18). Noch offen sind Langzeitbetrieb und ein Hörtest der Übergänge. Keine automatische Anpassung der Beatphase.

**22.12.2026 · Auto-DJ #13** – [Lokale Rotation](AUTO-DJ.md) mit vier Stunden Programm, Überblendung und Vorschau im Pilotbetrieb geprüft. Der rollierende 48-Stunden-Plan bleibt offen.

**21.12.2026 · Bibliothek #12** – [Lokaler MP3-Import](MUSIKBIBLIOTHEK.md), Filter und unabhängiges Vorhören im Browser geprüft. Keine automatische Freigabe für die Ausspielung. Sendeplan und Ersatzrotation bleiben separate Aufgaben (#9, #10).

**21.12.2026 · Dashboard #11** – Lokale Anzeige und Vorhören auf Port 18081 am laufenden Teststream geprüft. Start mit `python dashboard.py` gemäss [Anleitung](TESTSTREAM.md#lokales-dashboard). Die Anzeige ist lesend. Rollen und Sendersteuerung sind nicht Teil des Piloten.

**21.12.2026 · Architekturentscheid** – Interner Teststream mit Docker Compose, Liquidsoap und Icecast (#7). Start und Abnahme siehe [Teststream](TESTSTREAM.md). Nächste Schritte sind die lokale Planprüfung (#9) und der Test der Ersatzrotation (#10).

**21.12.2026 · GitHub Pages** – MusiCX Streaming erhält eine [Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/) mit Konzept, Beispielplan und Verweis auf MusiCX Core. Nur `site/` wird veröffentlicht. Der Workflow `pages` erzeugt zusätzlich `einstellungen.html`. Abnahme über Live-Seite und Konformitätsbericht #1.

Stand: **JJJJ-MM-TT (hh:mm)** – ein Satz zum Stand (letztes Release, laufender Meilenstein, was im Beta-Test ist).
[PROJEKTSTAND.md](PROJEKTSTAND.md) (aktuell), [PROJEKTSTAND-ARCHIV.md](PROJEKTSTAND-ARCHIV.md) (Verlauf), Konzepte in
`docs/KONZEPT-*.md`. Bei jeder Übergabe nachführen, spätestens wenn in einem Chat oder Thread alles erledigt ist –
danach wird er geschlossen.

## Start nächster Chat (Übergabe JJJJ-MM-TT, hh:mm)

**Zuerst lesen:** CLAUDE.md → AGENTS.md → dieser Abschnitt → PROJEKTSTAND.md → passende `KONZEPT-*.md`.

**Stand Code und CI**

- `main` = `abc1234` (kurz, was der letzte Commit war). Arbeitsbaum sauber? CI auf `main` grün?
- Letztes Release **v0.1.0** (Datum). Release in Arbeit? Nächstes nur auf ausdrückliche Freigabe.
- Prüfen: `python -m unittest discover -s tests` (Anzahl Tests, Dauer); weitere Prüfungen mit Befehl.

**Offene Issues und ihr Status**

| Issue | Meilenstein   | Status         | Inhalt / Testliste                                               |
| ----- | ------------- | -------------- | ---------------------------------------------------------------- |
| #1    | 0.2.0 – Thema | `_3 Beta-Test` | was zu testen ist                                                |
| #2    | Funktionen    | `_1 bereit`    | **nicht umgesetzt** – erst auf Wort von Projektverantwortliche:r |

Schliessen erst nach «getestet ok» bzw. abgehakter Testliste, ohne Status-Label und mit Versions-Meilenstein.

**Aufgaben für die nächste Version** (aus Chats; je ein Issue mit `triage` im Meilenstein der nächsten Version)

- #n – Kurztext (oder «keine»)

**Abgelegte Dateien aus Chats:** `docs/plan/…`, `docs/berichte/…`, `docs/entscheide/…`, `docs/pruefung/…` (oder «keine»)

**Hinweise für die Arbeit**

- Werkzeuge, Testdaten, Stolpersteine (z. B. Cache, Zugänge, was nur von Hand geht).

**Arbeitsregeln** (siehe AGENTS.md)

- Jedes Thema aus dem Chat → Issue mit Testliste; Status `_1 bereit` → `_2 in Arbeit` → `_3 Beta-Test`.
- Verbesserungen aus dem Test nur als Issue anlegen; umsetzen erst nach Freigabe.
- Releases nur nach ausdrücklicher Freigabe; `VERSION`, Tags und Releases nicht anfassen.
- Löschen nur nach Rückfrage.

## Sitzungen

Neueste oben. Je Sitzung: Datum und Zeit, Thema, umgesetzte Issues, Entscheide (mit Datum), Offenes. Ältere Sitzungen
gelegentlich gekürzt nach `PROJEKTSTAND-ARCHIV.md` verschieben.

### Sitzung JJJJ-MM-TT (hh:mm–) – Thema

- …

## Entscheide

Beschlüsse mit Datum, damit sie nicht erneut diskutiert werden («Entscheid JJJJ-MM-TT: …»). Dauerhafte Regeln
gehören zusätzlich in AGENTS.md.
