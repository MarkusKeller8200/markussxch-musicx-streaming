# Lokale Musikbibliothek

Der Pilot zeigt eine schreibgeschützte Ansicht der lokalen MP3-Sammlung. TagStudioSX bleibt für die Pflege zuständig. Die Bibliothek ist keine Freigabe für den Sendebetrieb. Die Testschleife läuft unabhängig weiter.

## Aus der Bibliothek ins DJ-Set

1. Mit «+ DJ-Set» Titel in der gewünschten Reihenfolge sammeln. Die Nummer am Titel zeigt seine Position. «Seite auswählen» ergänzt die sichtbaren Katalogtitel in Sortierreihenfolge. Die Auswahl bleibt bei Filter- und Seitenwechseln erhalten, bis die Seite neu geladen wird. Separate MP3-Importe stehen für die Set-Planung noch nicht zur Verfügung.
2. «An DJ-Set anhängen» öffnet den Editor und ergänzt den aktuellen Entwurf. «Rückgängig» nimmt die gesamte Ergänzung zurück. Für ein leeres Set vorher in DJ-Sets «Neues Set» wählen. Für Wiederholungen denselben Titel später nochmals anhängen. Die Obergrenze liegt bei 500 Einträgen.
3. Markierte Probleme beheben und die Übergänge vorhören. Bei fehlender Kataloglaufzeit verwendet MusiCX die gemessene Laufzeit nur bei identischer ID, Grösse und Änderungszeit. Ein Set mit fehlenden Laufzeiten bleibt für den Export gesperrt.
4. «M3U8 exportieren» sichert den Entwurf als UTF-8-Datei. «M3U importieren» lädt ihn wieder. Das Set enthält keine Audiodateien und keine absoluten Pfade. Die Dateinamen sind lokale MusiCX-IDs mit der Endung .mp3. Ohne passende ID versucht der Import die Zuordnung über Interpret und Titel. Gleichnamige Titel müssen bei Mehrdeutigkeit manuell zugeordnet werden.

Das MusiCX-Austauschformat ergänzt EXTINF um optionale Zeilen vor dem zugehörigen Titel. `#MUSICX:IN=0.125,OUT=114.567,FADE=8` enthält Sekunden. `#MUSICX-FX:` enthält ein JSON-Objekt mit Übergang, Bassmodus, Beatverschiebung und beiden Pegeln. Fremde Player können die Erweiterungen ignorieren. Für die Wiedergabe in Fremdsoftware sind die Originaldateien und passende Dateipfade erforderlich.

## Liedtext beim Vorhören

Bei einem Titel mit ID3-Lyrics erscheint unter dem lokalen Vorhörplayer «Liedtext». SYLT mit Millisekunden hat Vorrang vor einfachem USLT. Die Markierung folgt der Abspielposition auch beim Springen. Beim Titelwechsel oder Schliessen wird der vorherige Text entfernt. Der interne Dashboard-Endpunkt liest die MP3 erst beim Vorhören. Der öffentliche Player und der MP3-Stream erhalten keine Texte.

## Einzelne MP3-Dateien importieren

In der Bibliothek Dateien ablegen oder über «Dateien wählen» auswählen. «Importieren» speichert lokale Kopien unter `~/Music/MusiCX/Import` im Benutzerprofil des Dashboard-Prozesses. Maximal 64 MiB je Datei, mehrere Dateien werden nacheinander geprüft. «Nur Importe» grenzt die Liste auf diese Kopien ein. Die Rotation und der bestehende Katalog bleiben unverändert. Den Importordner ausserhalb des gescannten Musikordners halten.

Der Pilot prüft ID3v2 und unterstützte MPEG-1-Layer-III-Header. Er erkennt bytegleiche Kopien anhand des Inhalts auch bei anderem Dateinamen. Änderungen an Tags oder eine Neukodierung ergeben eine andere Datei. Fehlt der Zugriff auf einen gleich grossen Katalogeintrag, wird der Import vorsichtshalber abgebrochen.

Bei bestehenden Titeln «ID3 prüfen» wählen. Die Prüfung verwendet weder Dateinamen noch externe Beatdaten. Die Ampel aufklappen, um Hinweise für TagStudio zu sehen.

- Rot bedeutet, dass Titel, Interpret, geeignete BPM oder Tonart fehlen oder geprüft werden müssen.
- Gelb zeigt fehlendes Beatgrid oder einen fehlenden Outro-Cue an.
- Grün bestätigt die unterstützten Basisdaten. Die Takt-Eins kann noch nicht bestätigt werden.

## Audioanalyse

Nach einem Upload in der Bibliothek startet die Analyse automatisch. Bei vorhandenen Titeln «Audio analysieren» am Titel oder für die gefilterte Auswahl wählen. «Stoppen» lässt den aktuellen Titel fertiglaufen. Beim nächsten Durchlauf überspringt MusiCX bereits analysierte Dateien. Das Browserfenster für die Sammelprüfung offen lassen.

FFmpeg dekodiert jeweils eine MP3 von 30 Sekunden bis 30 Minuten. Zwischen zwei Titeln einer Sammelprüfung liegt eine halbe Sekunde Pause. Die Ergebnisse liegen lokal in der Tabelle `audio_bars_v3` der Qualitätsdatenbank. Bei geänderter Grösse oder Änderungszeit den Katalog aktualisieren und erneut analysieren. Für ältere Ergebnisse ohne Phrasenanalyse die Auswahl einmal neu analysieren.

MusiCX schätzt Intro und Outro aus dem Lautstärkeverlauf. Fehlt ein brauchbarer BPM-Wert, sucht die Analyse im Basssignal nach einem regelmässigen Puls. Die Beatphase am Anfang und Ende wird innerhalb einer Beatlänge verglichen. Mehr als 45 ms Unterschied markieren eine Abweichung. Das kann auch an einer ungenauen BPM-Angabe liegen. Schwache Impulse oder ein fehlender Pegelabfall bleiben als unsicher bzw. unklar sichtbar.

### Takt-Eins und automatische Planung

Bei stabiler Beatphase vergleicht MusiCX die Bassakzente in zwei getrennten Fenstern zu je 16 Takten. In beiden müssen mindestens zehn Takte dieselbe Position betonen. Zusätzlich prüft MusiCX, ob deutliche Pegelwechsel in beiden Titelhälften wiederholt an derselben Position im 4/4-Takt liegen. Widersprechen sich die beiden Schätzungen, bleibt die Eins unklar. Der angezeigte Rasterbeginn ist eine Zeitreferenz und kann vor dem hörbaren Einstieg liegen.

Bei der nächsten Planung prüft der Auto-DJ Datei-ID, Grösse, Änderungszeit, Dauer und Tempo. Passende stabile Analysen liefern Beatphase, Lautstärkeverlauf und Breaks ohne erneutes Dekodieren. Explizite Grids haben Vorrang. Nur mit zwei geschätzten Taktanfängen und genügend Platz für die Blende verschiebt die Planung beide Mixpunkte auf das Taktraster. Der Outro-Cue bleibt die späteste Startgrenze. Bei Unsicherheit greift die bisherige Planung. Der Mix Inspector kann die Position im konkreten Übergangsfenster weiter verfeinern.

Die Schätzung bestätigt keine musikalische Eins. Sie verändert weder MP3, ID3-Ampel noch laufende Übergänge und benötigt kein TagStudio-Projekt.

### Phrasen von 8, 16 oder 32 Takten

MusiCX vergleicht Abschnittswechsel in beiden Titelhälften. Pro Hälfte müssen mindestens drei aufeinanderfolgende Phrasenanfänge im gleichen Abstand vorliegen. Die Mehrheit der Wechsel auf der geschätzten Eins muss zum Raster passen. Ein konkurrierendes Muster im selben Abstand schliesst die Schätzung aus. Stimmen beide Hälften und die Schätzung der Eins überein, zeigt die Bibliothek die Phrasenlänge und den Rasterbeginn.

Die Planung bevorzugt zwei passende Phrasenanfänge, wenn keine ausgewählten Cues dagegenstehen. Dafür darf der Start auf A höchstens zwei Takte vorgezogen und auf B höchstens zwei Takte verschoben werden. Grenzen für Outro, Einstieg und Breaks gelten weiterhin. Unter «Warum diese Blende?» steht die Grundlage des Plans. Eine spätere Anpassung im Renderer oder eine manuelle Hörprobe kann davon abweichen.

### Gesang im Mixfenster

MusiCX liest aus synchronisierten ID3-Lyrics (SYLT mit Millisekunden und Inhaltstyp Lyrics) nur die Zeitpunkte. Bei einem Treffer erscheint im Studio ein Hinweis. Unbekannte Zeiträume bleiben ungeprüft. Aus normalen Lyrics lässt sich keine belastbare Gesangsdauer ableiten.

Für exakt markierte Gesangspassagen unterstützt der Pilot das optionale ID3-Feld `TXXX:MUSICX_VOCALS_MS`. Der Wert ist eine vollständige, aufsteigend sortierte Liste nicht überlappender Intervalle in Millisekunden, beispielsweise `[[12000,36000],[64000,82000]]`. Eine bewusst leere Liste `[]` steht für instrumental. Fehlende oder fehlerhafte Angaben zählen als unbekannt. Das Feld ist eine lokale Konvention und noch keine bestätigte TagStudio-Schnittstelle.

Die adaptive Auswahl prüft bei beidseitigen Markierungen den Zeitverlauf von Deck B einschliesslich der Tempoanpassung. Bei einer Überschneidung bevorzugt sie unter den geprüften Varianten einen passenden Übergang ohne Überlagerung. Manuell gesetzte Mixpunkte haben Vorrang. Ohne sichere Alternative gibt es keine erzwungene Gesangskorrektur. Diese Prüfung erkennt keine Stimme direkt aus dem Audiosignal.

## Sammelprüfung und Korrekturliste

1. Die Auswahl mit Suche, Genre, Tonart oder BPM eingrenzen. Die Zahlen in «ID3-Qualität» gelten für alle Treffer über sämtliche Seiten.
2. «Offene prüfen» liest die beim Start ausgewählten ungeprüften Titel und wiederholt Lesefehler. Importe sind bereits geprüft. Ein Durchgang umfasst höchstens acht Titel. «Stoppen» beendet die Prüfung nach dem aktuellen Durchgang. Mit «Offene prüfen» die verbleibenden Treffer prüfen.
3. Über die Ampel oder das betroffene Feld filtern. Bei Lesefehlern den Zugriff und bei geänderten Dateien den Katalog prüfen. Fehlende Angaben aufklappen und in TagStudio korrigieren.
4. «TagStudio · CSV» exportiert alle gefilterten Korrekturfälle und Lesefehler mit MusiCX-ID, Quelle, Interpret, Titel, BPM, Tonart, Status, Feldnamen und Hinweisen. Ungeprüfte und grüne Titel sind ausgeschlossen. Die Datei ist eine Arbeitsliste in UTF-8 mit Semikolon als Trennzeichen. Sie enthält keine Dateipfade und löst keine Änderungen in TagStudio aus.

MusiCX speichert Prüfergebnisse lokal in `quality-v1.sqlite3` neben dem Katalog. Nach Änderungen an Originalen den Ordner neu katalogisieren und die Bibliothek neu laden. Bei geänderter Dateigrösse oder Änderungszeit ist eine neue Prüfung erforderlich. Ein erneutes Laden im Browser allein scannt keine Originaldateien.

## Bestehenden Ordner katalogisieren

Im Stammordner mit Python ab Version 3.10 den gewünschten Ordner angeben. Den Beispielpfad durch den eigenen Pfad ersetzen.

```powershell
python music_library.py "D:\Musik"
python dashboard.py
```

[Musikbibliothek öffnen](http://127.0.0.1:18081/#library). Nach Änderungen den ersten Befehl erneut ausführen und «Neu laden» anklicken. Unveränderte Dateien werden anhand von Pfad, Grösse und Änderungszeit wiedererkannt. Ein Scan ersetzt den gesamten Katalog durch den gewählten Ordner inklusive Unterordner. Bei leerem Ordner oder fehlendem Zugriff auf den Stamm bleibt der bisherige Index bestehen. Nicht lesbare Einzeldateien und nicht unterstützte Formate werden gezählt und übersprungen.

## Lokale Daten

Der Index enthält absolute Pfade, Metadaten und Positionen der Cover. Er liegt unter Windows im Benutzerprofil unter `AppData/Local/Temp/MusiCX/catalog-v1.json`, auf anderen Systemen unter `~/.cache/MusiCX/catalog-v1.json`. Nach einer Cache-Bereinigung erneut einlesen. Weder den Index noch Musikdateien ins Repository übernehmen. Originale werden nur gelesen. Die Musik muss für das Vorhören und Anzeigen der Cover verfügbar bleiben.

## Bedienung

Suche über Titel, Interpret, Album, Genre, Jahr, Tonart und BPM. Alle Suchwörter müssen vorkommen. Genre, Camelot und BPM-Grenzen sind kombinierbar. Die Wiedergabe startet mit niedriger Lautstärke und lässt sich im Player vor- und zurückspulen. Beim Verlassen der Bibliothek endet die Vorschau.

## Grenzen

Unterstützt werden unkomprimierte Standardframes aus ID3v2.3 und v2.4, JPEG- und PNG-Cover sowie gängige Tonartangaben. Der Pilot liest Tags ohne vollständige Audiodekodierung. Der Upload prüft die Laufzeit anhand von MP3-Headern oder schätzt sie bei konstanter Bitrate. Vor Einsatz in einer Rotation ist eine gesonderte Medienprüfung erforderlich.

Das Dashboard ist nur für einen vertrauenswürdigen lokalen Rechner vorgesehen. Es hat keine eigene Anmeldung. Lokale Prozesse können auf die katalogisierten Medien zugreifen. Keine Portfreigabe oder Weiterleitung einrichten.
