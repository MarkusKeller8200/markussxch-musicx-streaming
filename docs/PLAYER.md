# MusiCX Live Radio

## Spielzeit und Mixbeginn

Die Zeitangaben stehen direkt unter der Steuerung. Im Hörerplayer liegen sie zwischen den abgerundeten Enden. Bis 510 Pixel Fensterbreite erhält der Mix-Countdown eine zweite Zeile.

Nach einem Neustart von `python player.py` liefert /now für bekannte Titel die Länge und den geplanten Mix-Out mit Blendenlänge in Sekunden. Die Position wird lokal durch Signalvergleich geschätzt und im Player um den erkennbaren Audiopuffer korrigiert. Die Zeitangaben beziehen sich auf das laufende Programm. Auch ohne gestartete Wiedergabe laufen sie weiter. Der Player zeigt bis zum Abgleich den Mixpunkt im Titel und anschliessend einen Countdown. Das iFrame übernimmt dieselben Angaben. Die lokale MP3-Datei und die Warteschlange bleiben intern. Der Abgleich braucht lokal FFmpeg und zählt vorübergehend als Hörverbindung.

Bei laufendem Icecast im Projektordner `python player.py` starten. Der Dienst läuft unabhängig vom Dashboard auf dem lokalen Rechner. Er nutzt dessen Python-Modul für die Zuordnung der Icecast-Titel zum lokalen Plan.

- [Hörerseite](http://127.0.0.1:18082/) mit Lautstärke, Wiedergabe, Titel, Cover und Live-Spektrum
- [Kompaktansicht](http://127.0.0.1:18082/embed) für iFrames
- [Audiostream](http://127.0.0.1:18000/musicx.mp3) als direkter MP3-Link

Über **Einbetten** die Vorschau öffnen und den Code kopieren. Die Wiedergabe beginnt mit einem Klick. Der Player ruft Titelinformationen alle fünf Sekunden ab. Der Browser kann den Ton einige Sekunden puffern.

```html
<iframe title="MusiCX Live Radio" src="http://127.0.0.1:18082/embed"
  width="100%" height="192" style="border:0;border-radius:16px"></iframe>
```

Der Code gilt nur für lokale Tests auf demselben Rechner. Für eine Veröffentlichung braucht es einen eigenen HTTPS-Endpunkt und eine dafür angepasste Host-Prüfung. Port 18081, Bibliothek und Icecast-Administration bleiben intern. Nur die Kompaktansicht lässt sich als Frame laden. Der Player liefert das aktuelle Cover, die aktuelle Titelmeldung und einen Proxy des Audiostreams. Er bietet keine Profilwechsel oder abrufbaren Einzeltitel an.
