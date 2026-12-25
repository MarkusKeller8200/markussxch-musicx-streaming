# DJ-Sets für 0.6.0 prüfen

Mit `node --test tests/studio.test.cjs` laufen die automatischen Prüfungen ohne Musikdateien. Sie prüfen die Daten und die geplanten Startzeiten. Browser-Speicher, Mausbedienung und Lautsprecher müssen separat geprüft werden.

## Manuelle Abnahme

In einem separaten Browserprofil drei lokale Testtitel verwenden. Die laufende Sendung und die produktive Bibliothek unverändert lassen.

1. [#38](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/38) Ein Set mit drei Titeln benennen, Ein- und Ausstieg markieren, speichern und erneut öffnen. Reihenfolge und Marken vergleichen. Im Testkatalog den mittleren Titel ausblenden, neu laden und «Titel fehlt» prüfen. Nach der Rückkehr derselben ID das Set erneut öffnen und die Marken vergleichen.
2. [#82](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/82) Den zweiten Übergang auswählen und die Blende auf der Wellenform verschieben. Beide Grenzen prüfen. Seite neu laden und die Auswahl kontrollieren. «Rückgängig» muss den vorigen Wert wiederherstellen. Bei knappem Speicher kann der Entwurf nur ohne Verlauf gespeichert werden.
3. [#83](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/83) Einen Basswechsel als Vorgabe speichern. Beim nächsten Wechsel mit anderem Tempo anwenden. Einstieg und Ende bleiben gleich. Ohne Tonart darf keine positive oder negative Bewertung erscheinen.
4. [#84](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/84) Bei je 20 Sekunden Spielzeit und Blenden von 8 und 4 Sekunden beginnen die Titel bei 0, 12 und 28 Sekunden. Das Set endet nach 48 Sekunden. Beim Laden stoppen und auf verspäteten Ton achten. Mit einer nicht lesbaren dritten Testdatei die Meldung und einen anschliessenden Neustart prüfen.
5. [#39](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/39) Ein Set mit 48 Sekunden in ein einminütiges Fenster einplanen. Die Reserve beträgt 12 Sekunden. Das Original bearbeiten, die Sendung verschieben und die gespeicherten Marken prüfen. Ein Set über 60 Sekunden darf sich in diesem Fenster nicht speichern lassen. Die Wochenansicht weist auf kürzere Fenster durch die Zeitumstellung hin. Der Übergang zum Auto-DJ ist separat im Sendebetrieb zu prüfen.
