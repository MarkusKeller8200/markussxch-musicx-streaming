# Jingles für spontane DJ-Sets

Lege die Ankündigung als `intro.wav` und die Rückkehransage als `outro.wav` in diesem Ordner ab. Dieses Paar heisst im Portal «Hauptordner». Für weitere Paare verwende je einen Unterordner, zum Beispiel `Club` oder `Afterhours`. Darin stehen wieder beide Dateien mit denselben Namen.

Beide Aufnahmen müssen unterschiedlich und hörbar sein. Speichere sie als WAV, PCM 16 Bit, 44,1 kHz, Stereo, maximal 120 Sekunden. Die Dateien bleiben lokal. Im HTTPS-Portal die Seite «Spontane DJ-Session» neu laden und das Paar wählen.

## Standard für die Station

Im HTTPS-Admin-Portal unter **Live Studio → Spontane DJ-Session** das Paar aufklappen und beide Ansagen lokal vorhören. Oben das gewünschte Jingle-Paar wählen, die Musikabsenkung einstellen und **Paar und Absenkung als Standard speichern** drücken. Das startet keine Sendung. Die Einstellung steht in `jingle-defaults.json` im Freigabeordner und gilt für künftige spontane Sessions. Eine andere Wahl beim Start überschreibt den gespeicherten Standard nicht.

12 dB sind voreingestellt. 0 dB lässt die Musik unverändert, 30 dB macht sie sehr leise. Die Startansage läuft über dem aktuellen Auto-DJ-Titel. Erst beim Live-Ton pausiert die Musik. Bei der Rückkehr läuft sie unter der Ansage weiter und erreicht am Ende wieder die normale Lautstärke. Das gilt auch bei einem Abbruch des DJ-Eingangs. Im Modus ohne DJ-Session-Modul bleibt der bisherige direkte Eingang unverändert.

## Kurzanleitung

Unter «Live-Eingänge» stehen der persönliche Mount und die Verbindungsdaten. Am selben Rechner gelten normalerweise Host `127.0.0.1`, Port `18091` und Login `source`. Verwende das Sendepasswort. Wähle MP3 mit 192 kbit/s, Stereo und 44,1 kHz.

- Mixxx · Einstellungen → Live-Übertragung → Icecast 2. Zum Start unter Optionen die Live-Übertragung aktivieren.
- VirtualDJ · Settings → Broadcast → Radio Server → IceCast. Nur bei verfügbarer MP3-Kodierung «Start Broadcast» wählen. OGG ist mit diesem Eingang inkompatibel.

Im HTTPS-Portal zuerst als Admin die DJ-Session mit Jingle-Paar starten. Innerhalb von 60 Sekunden Ton senden. Warte mit deiner Begrüssung bis nach der Ansage. Am Schluss «Zurück zum Auto-DJ» wählen und nach der Rückkehransage die Übertragung im DJ-Programm stoppen.

## Regie für die Aufnahmen

- Stimmen für Deutsch und Englisch – Holden und Sloane.
- MusiCXtream in deutschen und englischen Ansagen immer englisch als «Music Extreme» aussprechen, mit langem i in «Extreme». Die Schreibweise der Marke bleibt unverändert.
- Holden spricht «Markus» in einem Zug ohne Pause. Bei Sloane bleibt zwischen «Mar» und «Kuss» eine kurze Trennung von etwa 60 Millisekunden.
- Deutsch in neutralem Standardhochdeutsch ohne regionalen Akzent. Nur die Stimme aufnehmen.

## Aufnahmevorlagen

| Stil | intro.wav | outro.wav |
| --- | --- | --- |
| Radio | Jetzt übernimmt DJ Mar Kuss die Decks. Du hörst das Live-Set auf MusiCXtream. | Das war DJ Mar Kuss live auf MusiCXtream. Danke fürs Zuhören. Wir schalten zurück ins laufende Programm. |
| Club | Licht runter. Bass hoch. Jetzt live im Mix – DJ Mar Kuss! | Ein letzter Beat von DJ Mar Kuss. Und jetzt zurück zu MusiCXtream. |
| Kurz | Jetzt live an den Decks – DJ Mar Kuss! | Das war DJ Mar Kuss. Zurück zu MusiCXtream. |
| Persönlich | Schön, dass du dabei bist. Hier ist DJ Mar Kuss mit meinem Live-Set für dich. | Ich bin DJ Mar Kuss. Danke, dass du mit mir getanzt hast. Ich gebe zurück an MusiCXtream. |

## English voice scripts

| Style | intro.wav | outro.wav |
| --- | --- | --- |
| Radio | DJ Mar Kuss is taking over the decks. You're listening to a live set on MusiCXtream. | That was DJ Mar Kuss, live on MusiCXtream. Thanks for listening. Now, back to our regular show. |
| Club | Lights down. Bass up. Live in the mix, it's DJ Mar Kuss! | One last beat from DJ Mar Kuss. Now back to MusiCXtream! |
| Short | Live on the decks, DJ Mar Kuss! | That was DJ Mar Kuss. Back to MusiCXtream. |
| Personal | Glad you're here. I'm DJ Mar Kuss, and this live set is for you. | I'm DJ Mar Kuss. Thanks for dancing with me. Back to you, MusiCXtream. |
