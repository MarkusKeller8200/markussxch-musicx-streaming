# MusiCX · Zentrale Administration

Stand 22.12.2026 · #94–96

## Im lokalen Pilot verfügbar

Unter [Admin](http://127.0.0.1:18081/#admin) lässt sich das Monatslimit in dezimalen GB setzen. 0 deaktiviert das Limit. Je nach Vertrag zählen nur Upload, nur Download oder beide Richtungen. Der Balken im [Monitoring](http://127.0.0.1:18081/#system) wird ab 80 Prozent gelb und bei Erreichen des Limits rot. Die Anzeige unterbricht den Sender nie.

Der Dashboard-Dienst speichert Einstellungen lokal in SQLite. Beim Wechsel von der älteren Version genügt ein Neustart des Dashboard-Dienstes. Bis dahin stehen im Browser geschätzte Volumen aus höchstens sieben Tagen zur Verfügung. Eine in dieser Vorschau erfasste Einstellung nach dem Neustart im Admin-Bereich bestätigen.

## Messgrenzen

- Die Monatsgrenze ist der erste Kalendertag um 00.00 Uhr in der lokalen Zeitzone des Dashboard-Servers. Ein über die Grenze reichendes Messintervall wird zeitanteilig verrechnet.
- Icecast zählt die Netzwerkbytes des Containers inklusive interner Verbindungen. Auf Linux steht zusätzlich die Server-Netzwerkschnittstelle zur Verfügung. Standard ist die IPv4-Standardroute mit der niedrigsten Metrik. Für eine explizite Auswahl vor dem Start des Dashboard-Dienstes MUSICX_WAN auf den Schnittstellennamen setzen. Die Auswahl vor dem produktiven Einsatz mit dem VPS-Anbieter abgleichen.
- Der Zeitraumfilter ändert die Zeitraumzeile und die Diagramme. Monat und Gesamtvolumen bleiben unabhängig. Die Datenraten im Diagramm gelten immer für Icecast.
- MusiCX übernimmt beim ersten Messpunkt vorhandene Rohwerte. Die Rohdaten bleiben sieben Tage, die kompakten Verkehrsintervalle 40 Tage und die Gesamtsummen je Quelle dauerhaft gespeichert. Server- und Containerverkehr werden getrennt gezählt. Bei Wechsel der Schnittstelle bleiben die bisherigen Serverwerte in der Summe.
- Zählerwechsel, Rücksprünge und Messabstände über 90 Sekunden werden ausgelassen. Fehlende Intervalle können den ausgewiesenen Rest zu hoch erscheinen lassen. Für die Abrechnung gelten die Werte des Providers.
- Systemangaben beziehen sich auf den Dashboard-Host. In virtuellen Maschinen entspricht die CPU-Topologie der Sicht des Gasts. Der freie Speicherplatz bezieht sich auf das Anwendungslaufwerk. RAM wird in GiB dargestellt.

## Geplanter Ausbau der Administration · #95

| Bereich | Geplante Einstellungen |
| --- | --- |
| Sender | Stationsname, Zeitzone, Streamformat, Bitrate und Mounts |
| Auto-DJ | Tempo, Übergänge, Cue-Regeln, Ersatzrotation und Puffer |
| Medien | Bibliothekspfade, Import, Analyse und Speichergrenzen |
| Player | Darstellung, Einbettung, Lyrics und Standardlautstärke |
| Monitoring | Abrechnungsstichtag, Verbrauch vor Messbeginn, Warnschwellen, Benachrichtigungen und Aufbewahrung |
| Betrieb | Startverhalten, Prüfprozesse, Diagnose und Sicherung |
| Zugriffe | Rollen, Änderungsprotokoll und geschützte Verwaltung der Integrationen |

Zuerst die vorhandenen Einstellungen inventarisieren und je Feld Gültigkeitsbereich, Standardwert, erlaubte Werte und erforderlichen Neustart festlegen. Danach die bestehenden Dialoge schrittweise anbinden. Browserpräferenzen wie die Pegelanzeige bleiben personenbezogen. Für serverweite Änderungen sind eine Vorschau, Validierung, Rücknahme und ein Hinweis auf mögliche Sendeunterbrüche vorgesehen. Vor einer externen Freigabe braucht die Administration eine Zugriffskontrolle. Der Pilot bleibt lokal.
