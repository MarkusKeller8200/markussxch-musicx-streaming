# Lokale Musikbibliothek

Der Pilot zeigt eine schreibgeschützte Ansicht der lokalen MP3-Sammlung. TagStudioSX bleibt für die Pflege zuständig. Die Bibliothek ist keine Freigabe für den Sendebetrieb. Die Testschleife läuft unabhängig weiter.

## Einzelne MP3-Dateien importieren

In der Bibliothek Dateien ablegen oder über «Dateien wählen» auswählen. «Importieren» speichert lokale Kopien unter `~/Music/MusiCX/Import` im Benutzerprofil des Dashboard-Prozesses. Maximal 64 MiB je Datei, mehrere Dateien werden nacheinander geprüft. «Nur Importe» grenzt die Liste auf diese Kopien ein. Die Rotation und der bestehende Katalog bleiben unverändert. Den Importordner ausserhalb des gescannten Musikordners halten.

Der Pilot prüft ID3v2 und unterstützte MPEG-1-Layer-III-Header. Er erkennt bytegleiche Kopien anhand des Inhalts auch bei anderem Dateinamen. Änderungen an Tags oder eine Neukodierung ergeben eine andere Datei. Fehlt der Zugriff auf einen gleich grossen Katalogeintrag, wird der Import vorsichtshalber abgebrochen.

Bei bestehenden Titeln «ID3 prüfen» wählen. Die Prüfung verwendet weder Dateinamen noch externe Beatdaten. Die Ampel aufklappen, um Hinweise für TagStudio zu sehen.

- Rot bedeutet, dass Titel, Interpret, geeignete BPM oder Tonart fehlen oder geprüft werden müssen.
- Gelb zeigt fehlendes Beatgrid oder einen fehlenden Outro-Cue an.
- Grün bestätigt die unterstützten Basisdaten. Die Takt-Eins kann noch nicht bestätigt werden.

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
