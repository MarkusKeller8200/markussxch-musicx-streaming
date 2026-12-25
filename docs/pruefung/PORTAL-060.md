# MusiCXtream 0.6.0 · Lokaler Portaltest

Teil von [#217](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/217). Der getrennte Testzugang auf Port 18083 verwendet die vorhandene Dashboard-Logik und echte lokale Daten. Nur mit Testdaten und auf einem vertrauenswürdigen Einzelplatz verwenden. Der Start ändert keine Docker-Ports. Sender und Player benötigen keinen Portalprozess.

## Test starten

Im Projektordner mit Python 3.11 oder neuer und scrypt-Unterstützung ausführen. Konten gibt es erst, nachdem sie im Terminal angelegt wurden. Für beide Testkonten unterschiedliche Testpasswörter mit mindestens 15 Zeichen verwenden. Die Eingabe erfolgt verdeckt.

```sh
python portal.py password redaktion@example.test user
python portal.py password leitung@example.test admin
python portal.py serve --totp-file /pfad/ausserhalb/des/projekts/admin-codes.json
```

### Zweiter Faktor

Ohne `--totp-file` können nur Benutzer einsteigen. Bestehende Admins brauchen ebenfalls einen eigenen Schlüssel. Die Projektleitung richtet die Testschlüssel lokal ein. Keine Schlüssel per Chat, GitHub oder Kommandozeilenargument übertragen. Die JSON-Datei darf nur für das lokale Dienstkonto lesbar sein. Sie enthält je Admin die E-Mail-Adresse als Schlüssel und den persönlichen Base32-Wert der Authenticator-App als Text. Beispiel mit einem absichtlich ungültigen Platzhalter:

```json
{"leitung@example.test":"<persönlicher Base32-Wert>"}
```

Jeder Wert muss mindestens 20 zufällige Bytes darstellen. In der App Zeitverfahren (TOTP), SHA-1, 30 Sekunden und 6 Stellen wählen. Die Datei liegt ausserhalb des Projektordners. Änderungen erfordern einen Neustart des Testportals. Für den Serverbetrieb ist noch ein geschützter Schlüsselspeicher erforderlich.

Im Studio unter «Konten verwalten» ein Benutzerkonto anlegen, sperren, freischalten oder das Passwort zurücksetzen. Die eigene Rolle ist dort gesperrt. Die Ernennung zum Admin erfordert einen eingerichteten zweiten Faktor. Jede Änderung benötigt einen frischen eigenen Code. Eine falsche oder wiederholte Eingabe beendet die Admin-Sitzung. Die letzten 30 Änderungen im Portal werden mit Zeitpunkt (UTC), ausführendem Konto, Aktion und Ziel angezeigt. Ein Passwortwechsel im Portal hebt eine Sperre nicht auf.

[Portal öffnen](http://127.0.0.1:18083/). Den Benutzer und den Admin in zwei getrennten Browserprofilen testen. Der Link «Radio hören» führt zum unabhängigen [Player](http://127.0.0.1:18082/), sofern dieser läuft.

| Aufgabe | Ohne Anmeldung | Benutzer | Admin |
|---|---|---|---|
| Anmeldung öffnen und zum Player wechseln | Ja | Ja | Ja |
| Studio, Messwerte und Bibliothek ansehen | Nein | Ja | Ja |
| Import und Hörbewertung | Nein | Ja | Ja |
| Dienste, Sendersteuerung, Profile und Einstellungen ändern | Nein | Nein | Ja |

## Prüfen

- Ohne Anmeldung zeigt die Startseite das Anmeldeformular. Ein direkter Aufruf von `/api/library` liefert HTTP 401.
- Als Benutzer muss `/api/services` HTTP 403 liefern. Als Admin ist die Ansicht verfügbar. Keine Dienste für diesen Test neu starten.
- In einem zweiten Terminal mit `python portal.py role redaktion@example.test disabled` das Konto sperren. Der nächste API-Aufruf muss abgelehnt werden. Der geöffnete Tab prüft seine Sitzung alle 15 Sekunden und beim Zurückkehren.
- Mit `python portal.py role redaktion@example.test user` wieder freischalten. Die alte Sitzung bleibt ungültig. Zum Zurücksetzen des Passworts den Befehl `password` mit der gewünschten Rolle wiederholen. Er aktiviert das Konto.
- Abmelden und prüfen, dass eine neue Anmeldung nötig ist. Die Sitzung endet auch nach einer Stunde, einer weiteren Anmeldung desselben Kontos oder einem Neustart des Portals.
- Automatisiert mit `python -m unittest discover -s tests -p test_portal.py`. Die Tests verwenden den HTTP-Handler mit einer simulierten Verbindung und temporären Konten. Sie starten keinen Sender.

## Grenzen des Piloten

Das bestehende Dashboard auf Port 18081 ist weiterhin ein lokaler interner Dienst ohne Anmeldung. Der Portaltest schützt ausschliesslich Port 18083. Er ersetzt keine Absicherung des Rechners. Browser-Cookies gelten für den Host über Portgrenzen hinweg. Nur mit vertrauenswürdigen lokalen Diensten verwenden. Keine Portfreigabe, kein öffentlicher Proxy, keine echten Konten. Die Kontendatenbank liegt im Benutzerverzeichnis unter `.musicxtream/pilot/accounts.sqlite3`. Sitzungen liegen im Arbeitsspeicher. Das Portal speichert Studio-Einstellungen, DJ-Sets, Entwürfe und Wochenpläne je Konto in SQLite. Frühere lokale Browserdaten werden nicht übernommen. Musikbibliothek, importierte Audiodateien und Senderdaten bleiben gemeinsam. Bei konkurrierenden Änderungen meldet der zweite Tab einen Speicherkonflikt. Vor dem Neuladen offene Sets exportieren. Pro Konto gelten 8 MiB und 5000 Einträge. Bereits laufende Audioverbindungen werden bei einer Sperre nicht aktiv beendet.

Unter «Konten verwalten» stehen die letzten 30 Konto- und Betriebsaktionen. Für privilegierte Schreibzugriffe hält das Portal vor dem Aufruf Zeitpunkt, Admin und Aktionsart fest. Anschliessend ergänzt es den HTTP-Status. Dieser beschreibt die Antwort, ohne den Abschluss einer Hintergrundaufgabe zu garantieren. Bei fehlender Bestätigung bleibt «Ausgang offen» stehen. Ist das Protokoll vor dem Aufruf nicht verfügbar, wird die Aktion abgewiesen. Formulardaten, URL-Parameter und Sitzungscookies werden nicht in das Betriebsprotokoll übernommen.

Das lokale HTTP-Testportal mit Strg+C beenden, bevor Docker denselben Port übernimmt.

## Docker mit getrennten HTTPS-Zugängen

Die Kombination aus `compose.standalone.yaml` und `compose.portal.yaml` ersetzt die bisherigen lokalen Web- und Player-Ports. Sie setzt Docker Compose ab 2.24.4 voraus. Die letzte Datei verwendet [!override](https://docs.docker.com/reference/compose-file/merge/) für Ports und Volumes. Die Standalone-Datei allein bleibt der bisherige schreibgeschützte Monitor. Nur die Kombination aktiviert das Portal.

1. Die Standalone-Konfiguration inklusive privater `.env.standalone` vorbereiten. Den Wert `MXT_TLS_DIR` darin auf einen absoluten Ordner ausserhalb des Projekts setzen. Die Container laufen als UID 10001. Nur notwendige Leserechte erteilen.
2. Zwei getrennte Verzeichnisse `portal` und `player` darunter anlegen. Beide enthalten jeweils ein eigenes `cert.pem` mit Zertifikatskette und `key.pem` für den zugehörigen Namen. Die Vorgaben sind `localhost` für das Portal und `127.0.0.1` als IP-Adresse für den Player. Vertrauenswürdige Zertifikate mit passenden SAN-Einträgen verwenden. Die Parameter `MXT_PORTAL_NAME` und `MXT_PLAYER_NAME` müssen verschiedene Namen bezeichnen.
3. Unter `accounts/admin-codes.json` die persönlichen zweiten Faktoren wie oben einrichten. Für einen ausschliesslichen Benutzertest genügt ein leeres JSON-Objekt. Die Schlüsseldatei ist nur im Portal verfügbar.
4. Im Projektordner die Dienste vorbereiten. Passwörter werden im Terminal verdeckt abgefragt. Das Konto und der Katalog liegen im dauerhaften Volume `portal-data`. Das Verzeichnis `/music` wird schreibgeschützt eingebunden.

```sh
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.portal.yaml build
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.portal.yaml run --rm --no-deps web python3 portal.py password admin@radio.example admin
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.portal.yaml run --rm --no-deps web python3 portal.py password studio@radio.example user
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.portal.yaml run --rm --no-deps web python3 music_library.py /music
docker compose --env-file .env.standalone -f compose.standalone.yaml -f compose.portal.yaml up -d
```

[Portal](https://localhost:18083/) und [Player](https://127.0.0.1:18084/embed) getrennt öffnen. Beide Zugänge sind nur an die lokale IPv4-Adresse gebunden. Core, Datenbank, Sender und Icecast erhalten keine Host-Ports. Eine Freigabe nach aussen erfordert eine separate Entscheidung und eigene HTTPS-Konfiguration. Keine TLS-Prüfung ausschalten. Der Standalone-Sender bleibt eigenständig. Windows-Dienststeuerung und die lokale Radio-Warteschlange sind keine Fernsteuerung des Standalone-Senders.

## Prüfung

Der Linux-Test `ci_standalone.py` richtet über `ci_portal.py` nach dem bisherigen Sendertest eine kurzlebige HTTPS-Umgebung ein. Er kontrolliert Portfreigaben, Gastzugriff, Benutzeranmeldung und Planablage, abgewiesene Admin-Aufrufe und Abmeldung. Anschliessend stoppt er nur das Testportal. Die laufende Hörverbindung und eine neu aufgebaute Verbindung müssen weiterhin Daten empfangen. Der Sender muss dieselbe Container-ID behalten.
