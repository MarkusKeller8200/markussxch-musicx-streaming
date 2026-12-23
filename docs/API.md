# MusiCXtream · API v1

[OpenAPI 3.1 mit Beispieldaten](openapi.json) · [Betrieb und Tests](plan/STANDALONE.md) · [Fachmodell](SCHNITTSTELLEN.md)

Die HTTP-Version steht im Pfad. Titel und Plan verwenden unabhängig davon `schema_version: "0.1"`. Eine Instanz verwaltet genau eine Station. Der Core lauscht im internen Compose-Netz auf `http://core:8080`. Nur dort ist HTTP für den Austausch vorgesehen. Für andere Hosts verlangt der Client eine HTTPS-Basisadresse in `MXT_CORE`. Der Client folgt keinen Weiterleitungen.

| Rolle | Methode und Pfad | Bedeutung |
| --- | --- | --- |
| Ohne Schlüssel | GET /v1/status | API-Nummer und Core-Build |
| Worker | PUT /v1/media/{sha256} | Binäre MP3, maximal 64 MiB. Antwort enthält die dekodierte Dauer in ms |
| Worker | PUT /v1/tracks/{track_id} | Titel registrieren. `upload` zeigt fehlende Daten an |
| Administration | PUT /v1/stations/{station_id}/plans/latest | Vollständige Revision freigeben |
| Sender | GET /v1/stations/{station_id}/plans/latest | Letzte Freigabe abrufen |
| Sender | GET /v1/media/{sha256} | Medien der Freigabe holen |
| Sender | POST /v1/stations/{station_id}/events | Ereignis mit stabiler ID melden |
| Administration | GET /v1/stations/{station_id}/events | Letzte 100 Ereignisse, neueste zuerst |

Jede Rolle hat einen eigenen Schlüssel aus 48 hexadezimalen Kleinbuchstaben und Ziffern. Nur im Header `Authorization: Bearer <Schlüssel>` senden. Die Importaufgabe benötigt Worker und Administration, da sie nach dem Import selbst freigibt. Beispiel im internen Netz mit bereits gesetzter Umgebungsvariable und einer freigegebenen Station namens local

```sh
curl -fsS http://core:8080/v1/status
curl -fsS -H "Authorization: Bearer $MXT_SENDER" http://core:8080/v1/stations/local/plans/latest
```

JSON als UTF-8 mit Content-Length bis 4 MiB senden. Für eine neue Revision UTC-Zeit mit Z oder +00:00, höchstens drei Nachkommastellen und ganzzahlige Millisekunden verwenden. Pro Plan sind 1 bis 10 000 eindeutige Einträge zulässig. Der letzte hat keine Überlappung. Die übrigen dürfen maximal 15 Sekunden überlappen. Die Beispielsummen im Vertrag sind Platzhalter.

HTTP 200 meldet Erfolg. Bei identischem Plan liefert der Core `changed=false`, bei wiederholtem Ereignis `accepted=false`. Ein Konflikt mit derselben Ereignis-ID oder eine alte Planrevision ergibt 409. Ungültige Eingaben ergeben 400, fehlende oder falsche Rechte 403, unbekannte Routen oder Stationen 404, zu grosse Nutzdaten 413 und vorübergehende Betriebsfehler 503. Nach Zeitüberschreitung dieselbe Anfrage mit derselben ID wiederholen. Der Sender hält unbestätigte Ereignisse lokal vor. Der Core dedupliziert den Empfang. Der Sender speichert das letzte Ereignis zusammen mit dem Planfortschritt und stellt es beim Neustart erneut zu.

## Bestehende Oberflächen

Der Windows-Pilot behält die bisherigen Endpunkte. Sie gehören zur lokalen Bedienung. Für neue Integrationen gilt die Tabelle oben. Die Umstellung erfolgt je Funktion über einen Adapter mit parallelem Vergleich der Antworten.

| Oberfläche | Bestehende Pfade |
| --- | --- |
| Dashboard GET unter /api | status, monitor, services, library, library/quality, library/{id}/quality, cover/{id}, audio/{id}, lyrics/{id}, imports, test-channel, probes, probes/status, probes/{id}/{id}, mix-policy, reviews |
| Dashboard POST unter /api | library/analyse/{quelle}/{id}, imports, playback/{aktion}, test-channel/{aktion}, shadow-mix, services/{dienst}/restart, probes/resume, reviews, traffic, mix-policy, profile/{profil} |
| Player GET | /, /embed, /now, /musicx.mp3 und lokale Assets |

Der Compose-Monitor lässt nur statische Dateien, /api/status und /musicx.mp3 zu. Er zeigt die vom Sender zuletzt gemeldeten Builds an. /now gibt nur Hörerinformationen aus. Player und WebApp benötigen keine Core-Schlüssel. Vor einer Ablösung des Windows-Piloten Direktlink, iFrame, Metadaten, Titelfortschritt und laufenden Stream vergleichen. Der Standalone-Pilot unterstützt noch keine vollständige Studio-Steuerung.
