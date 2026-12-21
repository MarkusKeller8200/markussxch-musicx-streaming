# Auto-DJ im lokalen Pilotbetrieb

Docker Desktop starten. Bei noch fehlendem Katalog einmal `python music_library.py "D:\Musik"` mit dem eigenen Musikordner ausführen. Nach Änderungen an der Sammlung neu einlesen.

1. Optional mit `python autodj.py` einen Beispielplan berechnen.
2. Mit `python pilot.py dj` die Testtöne durch eine neue Musikauswahl ersetzen. Der Stream wird beim Wechsel kurz unterbrochen.
3. In einer zweiten Konsole `python dashboard.py` starten und das [Dashboard](http://127.0.0.1:18081/#dashboard) öffnen. Bei erkanntem Titel erscheinen drei Folgetitel.
4. Mit `python pilot.py up` zu den Testtönen zurückkehren.

Die Auswahl bildet eine Schleife von mindestens vier Stunden nach berechneter Laufzeit. Liquidsoap überblendet vier Sekunden. Auch vom Ende zum Anfang gelten höchstens vier BPM Differenz, kompatible Camelot-Tonarten und sechs andere Titel zwischen erkannten gleichen Interpreten. Die Regeln gelten pro Rotation. Die Laufzeit kann bei geschätzten MP3-Längen und tatsächlichen Übergängen abweichen. Beatgrid und Cue-Punkte werden noch nicht verwendet.

Jeder Start erzeugt einen neuen Ordner `mix-*` im lokalen MusiCX-Cache unter Windows im temporären Benutzerverzeichnis, unter Linux in `~/.cache/MusiCX`. Nur die ausgewählten MP3-Dateien werden kopiert und schreibgeschützt in Liquidsoap eingebunden. Der aktuelle Plan liegt in `rotation.json`. Alte Kopien bleiben liegen. Nach dem Stoppen können ungenutzte Mix-Ordner manuell entfernt werden. Musik, Katalog und Plan bleiben lokal.
