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

## Verdeckter Hörvergleich mit Prüftönen

`python mix_listening.py Hoerprobe` erzeugt einen neuen Ordner mit drei Paaren. Die Routine prüft vorab, ob Live, Vorbereitung, vorberechnete Wiedergabe und Hybrid im gesamten Ausschnitt identische PCM-Daten liefern. Nur dann stehen diese vier Varianten gemeinsam der einfachen Blende gegenüber. Die Reihenfolge wird für jedes Paar neu ausgelost.

1. Stelle die Lautstärke zunächst niedrig ein und lasse sie für beide Dateien gleich. Deaktiviere eine automatische Lautstärkeanpassung.
2. Höre pro Nummer A und B. Die Blende beginnt nach zwei Sekunden und endet zwei Sekunden vor dem Schluss.
3. Trage in `Bewertung.csv` die bevorzugte Variante oder «gleich» ein. Achte auf Lautstärkesprünge, Klicks und Pausen.
4. Öffne erst danach `Aufloesung.csv`. Die Messwerte beziehen sich nur auf die Blende. Die WAV-Dateien behalten ihren Originalpegel.

| Paar | Live RMS in dBFS | Einfach RMS in dBFS | Spitzenwert Live / Einfach |
|---|---:|---:|---:|
| 1 | −35,92 | −37,68 | 1359 / 996 |
| 2 | −35,92 | −37,68 | 1416 / 1012 |
| 3 | −35,92 | −37,68 | 1409 / 1012 |

Im Windows-Test vom 26.12.2026 erreichte kein Sample die Grenzen des 16-Bit-Bereichs. Die einfache Blende war bei diesen Prüftönen im Effektivpegel jeweils 1,76 dB leiser. Das ist keine subjektive Qualitätsbewertung. Für Basswechsel, Beatphase und Stimmen zusätzlich freigegebenes Programm auf dem Zielgerät anhören.
