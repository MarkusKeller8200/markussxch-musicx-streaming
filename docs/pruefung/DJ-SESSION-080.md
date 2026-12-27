# Spontane DJ-Session im lokalen Pilotbetrieb

Eine spontane Session braucht keinen Kalendereintrag. Sie übernimmt den laufenden Hörerstream. Nur eigene oder ausdrücklich freigegebene Inhalte verwenden. Die öffentliche Ausstrahlung bleibt gesperrt.

## Vorbereitung

1. Das bestehende HTTPS-Portal mit Admin-Konto, DJ-Profil und Live-Eingang einrichten. Die [DJ-Anleitung](LIVE-080.md) und die [Quellenliste](FREMDSTREAM-080.md) gelten auch hier. Bei ausschliesslich direktem Eingang eine leere Liste `[]` hinterlegen.
2. Zwei eigene unterschiedliche Dateien `intro.wav` und `outro.wav` in einem separaten Ordner vorbereiten. Beide müssen hörbar sein. Format PCM16 Stereo mit 44,1 kHz, maximal 120 Sekunden. Standard ist der Ordner [Jingles](../../Jingles/README.md). Für jedes weitere Paar einen Unterordner anlegen. `MXT_SESSION_DIR` kann auf eine andere Ablage zeigen.
3. Die Compose-Dateien in dieser Reihenfolge kombinieren. Nur in einer Sendepause aktivieren.

```sh
docker compose -f compose.standalone.yaml -f compose.portal.yaml -f compose.live.yaml -f compose.relay-plan.yaml -f compose.relay-admin.yaml -f compose.adhoc.yaml up -d --build
```

Das zusätzliche Modul ersetzt im Pilotbetrieb die automatische Übernahme des direkten DJ-Eingangs. Erst nach dem Start im Portal wird ein Eingang zugelassen. Alle konfigurierten DJ-Profile können sich in diesem Zeitfenster verbinden. Das erste erfolgreich verbundene Profil belegt den Eingang. Für eine Probe nur das vorgesehene Profil einrichten.

## Jingles prüfen

Beide Ansagen im Portal vorhören. Ein Paar und beispielsweise 12 dB als Standard speichern. Nach erneutem Aufruf die Einstellung kontrollieren. Zum Vergleich einmalig 6 dB wählen. Der gespeicherte Standard soll unverändert bleiben. Die Musik soll während der Ansagen weiterlaufen und nur für die Live-Quelle pausieren. Bei Rückkehr auch nach einem Abbruch die normale Lautstärke prüfen. [#265](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/265)

## Durchführung

1. Im HTTPS-Portal als Admin anmelden. Im Live Studio «Spontane DJ-Session starten oder beenden» öffnen.
2. Mixxx oder VirtualDJ oder eine freigegebene URL auswählen. Jingle-Paar und maximale Live-Zeit wählen und starten. Der Sender prüft die beiden Ansagen und reservierte Zeiten im freigegebenen Pilotplan. Unveröffentlichte Entwürfe sind nicht berücksichtigt.
3. Bei direkter Verbindung innerhalb von 60 Sekunden die Übertragung mit Ton starten. Bei einer URL holt ein separater Dienst die freigegebene Quelle. Unterstützt sind öffentliche HTTPS-Direktlinks auf MP3 mit Audio-Typ audio/mpeg, ohne Weiterleitungen. Der Sender selbst bleibt im internen Netz.
4. «Aktualisieren» zeigt den Status. Erst nach einem hörbaren Signal folgt die Ankündigung. Mit «Zurück zum Auto-DJ» beenden. Das Schliessen des Browserfensters stoppt die Session nicht. Danach die Übertragung im DJ-Programm trennen.
5. Am selben Hörer prüfen, ob die Rückkehransage vollständig spielt und das vorherige Programm an der pausierten Stelle weiterläuft. Mit Verbindungsabbruch, abgelaufener Freigabe und Zeitlimit wiederholen. Ein Ausfall des Senders selbst kann die Ansage verhindern.

## Stand der Prüfung

Die Tests verwenden künstliche Signale. Die externe Quelle, die beiden DJ-Programme und die vollständige Docker-Kombination sind noch separat vor Ort zu prüfen. [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261)
