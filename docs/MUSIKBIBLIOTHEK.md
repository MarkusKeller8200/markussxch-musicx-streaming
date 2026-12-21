# Lokale Musikbibliothek

Der Pilot zeigt eine schreibgeschützte Ansicht der lokalen MP3-Sammlung. TagStudioSX bleibt für die Pflege zuständig. Die Bibliothek ist keine Freigabe für den Sendebetrieb. Die Testschleife läuft unabhängig weiter.

## Import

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

Unterstützt werden unkomprimierte Standardframes aus ID3v2.3 und v2.4, JPEG- und PNG-Cover sowie gängige Tonartangaben. Der Pilot liest Tags ohne vollständige Audiodekodierung. Fehlende Laufzeiten werden nicht geschätzt. Vor Einsatz in einer Rotation ist eine gesonderte Medienprüfung erforderlich.

Das Dashboard ist nur für einen vertrauenswürdigen lokalen Rechner vorgesehen. Es hat keine eigene Anmeldung. Lokale Prozesse können auf die katalogisierten Medien zugreifen. Keine Portfreigabe oder Weiterleitung einrichten.
