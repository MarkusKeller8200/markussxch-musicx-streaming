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

Das bestehende Dashboard auf Port 18081 ist weiterhin ein lokaler interner Dienst ohne Anmeldung. Der Portaltest schützt ausschliesslich Port 18083. Er ersetzt keine Absicherung des Rechners. Browser-Cookies gelten für den Host über Portgrenzen hinweg. Nur mit vertrauenswürdigen lokalen Diensten verwenden. Keine Portfreigabe, kein öffentlicher Proxy, keine echten Konten. Die Kontendatenbank liegt im Benutzerverzeichnis unter `.musicxtream/pilot/accounts.sqlite3`. Sitzungen liegen im Arbeitsspeicher. Bestehende Browserdaten des Studios sind noch nicht pro Konto getrennt. Bereits laufende Audioverbindungen werden bei einer Sperre nicht aktiv beendet.

Unter «Konten verwalten» stehen die letzten 30 Konto- und Betriebsaktionen. Für privilegierte Schreibzugriffe hält das Portal vor dem Aufruf Zeitpunkt, Admin und Aktionsart fest. Anschliessend ergänzt es den HTTP-Status. Dieser beschreibt die Antwort, ohne den Abschluss einer Hintergrundaufgabe zu garantieren. Bei fehlender Bestätigung bleibt «Ausgang offen» stehen. Ist das Protokoll vor dem Aufruf nicht verfügbar, wird die Aktion abgewiesen. Formulardaten, URL-Parameter und Sitzungscookies werden nicht in das Betriebsprotokoll übernommen.

Vor externem Betrieb fehlen insbesondere isolierte HTTPS-Zugänge für Player und Portal, Trennung der Benutzerdaten sowie Docker- und Ausfalltests. Das Testportal mit Strg+C beenden.
