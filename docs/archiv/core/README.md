# MusiCX Core · Archiv vom 23.12.2026

Die aktuelle Dokumentation steht unter [Programmplanung](../../CORE.md), [Schnittstellen](../../SCHNITTSTELLEN.md) und [Ausspielung](../../KONZEPT.md). Das [Beispiel](../../../examples/sendeplan.json) verwendet fiktive Medien. Laufende Arbeiten gehören ins gemeinsame Repository.

## Was übernommen wurde

- [Git-Sicherung](core.bundle) des früheren Repositorys `MarkusKeller8200/markussxch-musicx` mit allen 69 Dateien des Hauptzweigs, der ursprünglichen Website und dem bisherigen Blueprint. Der aktive Blueprint und die Releases von Streaming bleiben massgebend.
- [Texte der drei Issues und fünf Pull Requests](github.json) mit Kommentaren und Status zum Übernahmezeitpunkt. Nummern und Links darin beziehen sich auf das alte Repository. Die Einträge sind eine Momentaufnahme. GitHub-interne Verknüpfungen, Berechtigungen, Protokolle von Actions und Einstellungen werden hiermit nicht wiederhergestellt.
- Die Klarstellung aus Core-Issue 7 und PR 8 ist in das Gesamtkonzept eingeflossen. Der Änderungsvorschlag aus Core-PR 2 für CodeQL ist im Archiv enthalten. Die aktive Aktualisierung erfolgt über den vorhandenen Streaming-PR 2.

## Wiederherstellung

Aus diesem Verzeichnis in ein neues, leeres Ziel klonen.

```sh
git clone -b main core.bundle musicx-core
git -C musicx-core fsck --full
git -C musicx-core branch -a
git -C musicx-core rev-list --all --count
```

Erwartet werden 16 verschiedene Commits. Der Hauptzweig endet bei `0412fc43e870e6e2b46c71273e64eff17c25149d`. Neben `feature/musicx-pilot` und dem Dependabot-Zweig sind die ursprünglichen PR-Stände 4, 5 und 6 unter `archive/pr-4` bis `archive/pr-6` gesichert. Es gab keine Tags und keine Releases.
