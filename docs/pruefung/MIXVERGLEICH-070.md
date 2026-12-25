# Mixpunkte und Ressourcen unter Windows

Messung vom 26.12.2026 für [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198). Zum Wiederholen dreimal mit `python mix_benchmark.py --profile neuer-ordner` ausführen, pro Lauf mit einem frischen Zielordner. Vier synthetische Titel ergeben drei Übergänge und 154 Sekunden PCM je Modus.

| Modus | Höchste CPU in % eines Kerns | Maximaler Arbeitsspeicher in MiB |
|---|---:|---:|
| live | 88,16 | 50,95 |
| prepare | 104,41 | 51,41 |
| prepared | 84,02 | 50,03 |
| hybrid | 86,39 | 52,50 |
| simple | 75,56 | 50,83 |

Alle 45 Mixpunkte lagen genau am vorgesehenen PCM-Frame. Die vier komplexen Varianten lieferten identische Bytes, die einfache Blende dieselbe Länge (27’165’600 Bytes). Die Messung vergleicht die ausgegebene Framezahl vor der Blende mit dem Zeitplan. Hörbare Beatgenauigkeit bleibt separat zu prüfen.

Pro Modus und Lauf gab es nur drei bis sechs CPU-Messfenster ab 100 ms. Zeitauflösung und parallele Arbeit können Werte über 100 % ergeben. Die Maxima gelten für den Python-Prozess einschliesslich Messung. FFmpeg-Kindprozesse und Container fehlen. Reihenfolge und Cache beeinflussen den Vergleich. Für die Betriebsentscheidung fehlen noch Messungen auf Zielhardware mit NAS und realem Programm.
