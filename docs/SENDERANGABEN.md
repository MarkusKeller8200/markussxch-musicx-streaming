# Sendermarke, Betreiber und Datenschutz

Die lokale Datei station.json enthält ausschliesslich Angaben zur Veröffentlichung. Keine Schlüssel, internen Pfade, privaten Protokolle oder Zugangsdaten eintragen. Änderungen werden bei der nächsten Seitenanfrage sichtbar. Die Datei zuerst in einer getrennten Testinstallation prüfen.

1. Lege ausserhalb des Projekts einen eigenen Ordner für die öffentlichen Senderangaben an. Kopiere das Beispiel unten nach station.json und ergänze alle zutreffenden Angaben. Leere Felder bleiben als offen sichtbar.
2. Setze MXT_STATION_DIR für Dashboard und Player auf diesen Ordner. In Docker den Ordner in web und player schreibgeschützt einbinden und die Variable auf den Pfad im Container setzen. Dieselbe Konfiguration in beiden Diensten verwenden.
3. Optional logo.jpg als JPEG bis 512 KiB ohne private Metadaten ablegen. Die Farben als sechsstellige Hexwerte angeben. Ohne eigene Marke verwendet der Player MusiCXtream. Das Dashboard behält die Softwaremarke. Für Docker kannst du MXT_PUBLIC_DIR auf den absoluten Pfad zum öffentlichen Ordner setzen und -f compose.station.yaml als letzte Compose-Datei ergänzen. UID 10001 braucht Leserechte. Prüfe die Konfiguration zunächst mit config -q. Der Standalone-Sender verwendet den Stationsnamen beim nächsten Aufbau der Icecast-Verbindung. Steuerelemente und reservierte technische Namen führen zum Standardnamen. Die Pilot-Engines behalten ihre technischen Kennungen.
4. Prüfe die Vorschau unter Hilfe & Info, die öffentliche Seite /info und den Link in /embed auf dem Testsystem. Mit python station_info.py prüfst du die Vollständigkeit der Textfelder. Das ersetzt keine inhaltliche Prüfung und blockiert keinen Dienststart.
5. Sichere den Ordner und seine Einbindung separat. Nach Wiederherstellung beide Dienste mit demselben Pfad starten und Logo, Farben und Texte erneut prüfen.

```json
{
  "name": "Radio Beispiel",
  "accent": "#59ddff",
  "secondary": "#bf9aff",
  "operator": "",
  "contact": "",
  "responsible": "",
  "terms": "",
  "purposes": "",
  "recipients": "",
  "retention": "",
  "requests": "",
  "storage": "",
  "statistics": "",
  "reports": "",
  "scope": "",
  "review": "",
  "music": "",
  "art": "",
  "lyrics": "",
  "ai": "",
  "broadcast": ""
}
```

## Vor einem öffentlichen Betrieb prüfen

- Nenne unter operator, contact und responsible den Betreiber, eine öffentliche Kontaktmöglichkeit und die Verantwortlichkeiten. terms ist optional. requests nennt die Anlaufstelle für Datenschutzanfragen.
- Dokumentiere unter purposes, recipients und retention die tatsächlichen Zwecke, Empfänger, Zugriffsprotokolle und Fristen von Player, Icecast, Proxy, Hosting und Sicherungen. Ein eingebetteter Player stellt schon beim Laden eine Verbindung zum ausliefernden Server her.
- Beschreibe unter storage und statistics die aktive Installation. Der lokale Pilot kann die Client-IP über eine lokale Tabelle einer Region zuordnen. Er gruppiert Orte ohne Speicherung der Adresse in der Ortstabelle. Verwaiste Einträge werden beim nächsten Messlauf nach 120 Sekunden entfernt. Die Messhistorie umfasst sieben Tage. Verkehrsdaten liegen für 40 Tage sowie als Gesamtsummen vor. Prüfe zusätzliche Browser- und Serverdaten getrennt.
- Beschreibe unter reports, wie Rückmeldungen und vertrauliche Meldungen eingehen und aufbewahrt werden. Prüfe externe Verweise und Dienstleister. Die Infoseite lädt keine fremden Inhalte nach.
- Erkläre Musik, Cover, Texte, KI-Beiträge und Ausstrahlung getrennt in music, art, lyrics, ai und broadcast. Trage bei nicht genutzten Funktionen eine sachliche Begründung ein. Halte geprüfte Installation und Geltungsbereich unter scope sowie verantwortliche Person und Prüfdatum unter review fest.
