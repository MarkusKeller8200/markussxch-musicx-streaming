# MusiCXtream auf der DS918+ mit HTTPS

Stand 02.01.2027 · Installations- und Prüfbericht für [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284) und [#62](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/62)

## Was wurde geprüft?

Auf der DS918+ läuft ein eigener Sender mit Musik aus dem NAS-Ordner. Der Betreiber hat die Wiedergabe im lokalen Netz sowie den Webplayer und den MP3-Direktstream von ausserhalb bestätigt. Die HTTPS-Erweiterung gehört zu dieser Installation. Die [Standardinstallation](../../DS918.md) startet lokal.

| Prüfung | Ergebnis | Nachweis |
| --- | --- | --- |
| Erststart unter DSM | Bestanden | Der Container Manager startete die Dienste. Nach den Prüftönen spielte der Sender eigene MP3-Dateien. |
| Neustart der Docker-Projekte | Bestanden | Beide Projekte meldeten Exit-Code 0. Nach dem Anlauf zeigte der Monitor «Auf Sendung» und wieder einen Musiktitel. |
| Player über die Docker-Bridge | Bestanden | HTTPS mit Zertifikatsprüfung, GET /embed und GET /musicx.mp3 lieferten HTTP 200 mit text/html und audio/mpeg. |
| Öffentlicher HTTPS-Zugriff | Bestanden | Swisscom-Messungen aus Luzern und Zürich lieferten HTTP 200 für /embed und /now. Der Betreiber bestätigte die externe Audiowiedergabe. |
| Interner Zugang | Lokal bestätigt | Der HTTP-Player funktionierte. Der Browser-Test über den internen HTTPS-Port endete mit einem Timeout. Die spätere Rückmeldung zum internen Betrieb nannte kein Protokoll. |
| DSM-Neustart | Bestätigt | Am 02.01.2027 bestätigte der Betreiber den automatischen Wiederanlauf mit eigener Musik nach dem Neustart des NAS. |

## Aufbau der geprüften Installation

1. Das [DS918+-Projekt](../../DS918.md) im Container Manager anlegen. Die Musik nur lesend einbinden. Auf dem NAS ist keine separate Python-Installation nötig. Für den ersten Test warten, bis der Monitor eigene Titel anzeigt und der Player sie abspielt.
2. LAN 1 für die Verwaltung verwenden. Den lesenden Monitor auf LAN 1, Port 18081, beschränken. Den Player an LAN 2 auf Port 18082 binden. Die Adressen stabil halten und bei DHCP die Zuweisung vor einem Neustart prüfen.
3. Unter **Systemsteuerung → Netzwerk → Allgemein → Erweiterte Einstellungen** mehrere Gateways aktivieren, sofern beide Schnittstellen wie hier unterschiedliche Subnetze und eigene Gateways haben. LAN 1 bleibt Standard. Vor der Änderung die Auswirkungen auf andere NAS-Dienste prüfen.
4. Dem Dienst `player` zusätzlich das interne Bridge-Netz `playerlink` geben. Im separaten Traefik-Projekt das von Compose erzeugte Netz als externes Docker-Netz referenzieren. Nur der Player und Traefik sind Mitglieder. Traefik behält sein eigenes Standardnetz für die Zertifikatserneuerung.
5. Traefik auf LAN 2 an TCP 18444 binden und auf Containerport 8443 abbilden. Nur Anfragen für den Radio-Host an `http://player:18082` leiten. Beim Weiterleiten den vom Player erwarteten Host mit LAN-2-Adresse und Port 18082 setzen. In der geprüften Installation setzt eine Headers-Middleware diesen Wert bei aktiviertem `passHostHeader`.
6. Das Zertifikat über Let's Encrypt mit DNS-01 beziehen. Den auf die benötigte Zone und Absender-IP beschränkten Cloudflare-Token als geschützte Datei einbinden. ACME-Daten persistent speichern. Keine Schlüssel, Token oder lokalen Konfigurationsdateien ins Repository übernehmen.

## Adressen und Zugriffsgrenzen

| Zweck | Adresse mit Platzhalter |
| --- | --- |
| Sendemonitor | `http://<LAN-1-Adresse>:18081/` |
| Player im LAN | `http://<LAN-2-Adresse>:18082/embed` |
| HTTPS mit internem DNS | `https://<Radio-Host>:18444/embed` |
| Öffentlicher Webplayer | `https://<Radio-Host>:8443/embed` |
| MP3 für Radiogeräte | `https://<Radio-Host>:8443/musicx.mp3` |
| Aktueller Titel | `https://<Radio-Host>:8443/now` |

Öffentliches DNS verweist auf die WAN-Adresse. Intern löst die ZyWALL denselben Namen zur LAN-2-Adresse auf. Die Firewall übersetzt WAN1 TCP 8443 auf LAN 2 TCP 18444. Die ältere HTTP-Regel für 18082 wurde beim HTTPS-Test nicht entfernt. Ihren Bedarf separat prüfen. DSM, Studio, Monitor und Icecast-Verwaltung gehören nicht in die öffentliche Weiterleitung.

## Wiederanlauf und Fehlersuche

- Beim Stoppen zuerst Traefik anhalten. Beim Starten zuerst das Senderprojekt starten und prüfen, ob die Bridge existiert. Danach Traefik starten. Volumes für Medienzustand und Zertifikate erhalten.
- Bei Prüftönen den Import und die Programmreserve kontrollieren. Erst einen echten Titel und einen Titelwechsel prüfen, bevor der Sender als betriebsbereit gilt.
- Bei einem TCP-Timeout die WAN-Übersetzung und den Rückweg über LAN 2 prüfen. Vor der Gateway-Änderung verwarf die ZyWALL Antwortpakete als IP-Spoofing. Der Schutz blieb aktiviert.
- Bei erfolgreichem TLS-Aufbau ohne HTTP-Antwort die gemeinsame Bridge und die Dienstadresse prüfen. Der frühere Umweg über die NAS-Adresse verursachte hier einen Timeout. Bei HTTP 403 die Host-Prüfung kontrollieren.
- Bei einem internen HTTPS-Fehler den Radio-Host am Client auflösen und mit der LAN-2-Adresse vergleichen. Ein HTTPS-Aufruf über die IP allein scheitert bei strikter SNI-Prüfung.
- Von ausserhalb des WLANs den Player öffnen, Wiedergabe starten und danach die direkte MP3-Adresse testen. GET verwenden. Der getestete Player beantwortete HEAD mit HTTP 501.
- Für eine Rückkehr zum lokalen Betrieb die öffentliche Radio-Freigabe zurücknehmen, den Proxy stoppen und den lokalen Player prüfen. Den Projektordner und die Volumes behalten.

## Abgrenzung

Die technische Erreichbarkeit ist bestätigt. Der Betreiber bestätigte am 02.01.2027 die vollständige Prüfung der 17 [Betreiber-, Datenschutz- und Rechteangaben](../SENDERANGABEN.md) und gab diese Installation für den öffentlichen Betrieb frei. Siehe [#62](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/62). Die Bestätigung aus [#187](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/187) gilt nur lokal.

Der [Hardwarevergleich](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196) und der [48-Stunden-Test](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67) sind separate Prüfungen. Die automatische Erneuerung wurde eingerichtet. Ein abgeschlossener Erneuerungszyklus wurde hier nicht beobachtet.
