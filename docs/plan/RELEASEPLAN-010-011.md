# Releaseplan für MusiCXtream

Stand 02.01.2027 · Zuletzt veröffentlicht wurde 0.9.0. Für die DS918+ sind Wiederanlauf und Freigabe in der [HTTPS-Dokumentation](../pruefung/DS918-HTTPS.md) bestätigt. [#284](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/284) und [#62](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/62) sind abgeschlossen. Die Abnahme gilt für diese Installation.

## [0.10.0 – Serverbetrieb, Sicherheit und Webradio](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/13)

11 offene Issues. Ziel ist eine Installation, die sich auf einem zweiten System wiederholen, überwachen und bei Problemen zurücksetzen lässt.

| Reihenfolge | Arbeit | Nachweis |
| --- | --- | --- |
| 1 | Mobiler Player [#64](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/64) und Einbettung [#63](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/63) | Netzwechsel, Sperrbildschirm und Offline-Anzeige nach dem Prüfablauf unten protokollieren. |
| 2 | Programmreserve [#300](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/300) | Auf dem NAS nach Übernahme mindestens 48 Stunden bestätigen. Der Dauertest bleibt in 0.11.0. |
| 2 | Import [#291](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/291) und Compose [#289](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/289) | Import abgenommen. Der [Test](../../tests/test_nas_early.py) kontrolliert die Erweiterung und die vollständige Übergabe. Den Compose-Anhang beim stabilen Release prüfen. |
| 3 | Build [#287](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/287), Images [#201](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/201) und Einrichtung [#202](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/202) | Veröffentlichung auf bestätigten stabilen Commit von main begrenzen. Auf leerem x86-64-System anonym nach Version und Digest starten. Zweite Person prüft die Anleitung einschliesslich DSM und Offline-Import. |
| 4 | Updates [#203](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/203) und Überwachung [#206](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/206) | Sicherung an Testdaten wiederherstellen. Fehlerhaftes Update und Audioausfall auslösen, Rückkehr messen. Alarm und unabhängigen Betrieb bei Ausfall der Verwaltung prüfen. |
| 5 | Kapazität [#205](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/205) und optionales Relay [#204](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/204) | Nur isoliert testen. Abbruchgrenzen vorab festlegen. Mit 1, 10, 50 und 100 Hörern messen, bei Reserve mit 250 und 500. Ablehnung bei Volllast, verschlüsselte Einspeisung, Ersatzmusik, Rückkehr und Kostenvergleich dokumentieren. |

### Prüfung des Players

1. Auf einem Mobilgerät starten und den Bildschirm sperren. Titel, Interpret und Cover beim Titelwechsel prüfen. Über den Sperrbildschirm pausieren. Ein Netzwechsel darf die Musik danach nicht starten.
2. Wieder starten, WLAN verlassen und über Mobilfunk weiterhören. Eine von beiden Netzen erreichbare URL verwenden. Ausfall und Rückkehr protokollieren. Ohne Netz muss der Player warten. Bei Rückkehr darf nur eine Wiedergabe laufen.
3. Im Testsystem die Antwort von `/now` länger als acht Sekunden verzögern. Die Anzeige wechselt auf offline. Nach Wiederherstellung erscheinen aktuelle Daten. Eine verspätete Antwort darf neuere Titel nicht überschreiben.
4. Die Vorschau von `/embed` auf Desktop und Smartphone jeweils online und offline prüfen. Betriebssystem, Browser, Ergebnis und Unterbrechungsdauer im Issue festhalten.

### Freigabe und Nachkontrolle

Vor der Freigabe den Build ohne Veröffentlichung prüfen und die Installation mit vorhandenen Testartefakten proben. Offene Abnahmen sichtbar lassen. Bei fehlender Relay-Umgebung vor dem Release über die Zuordnung von [#204](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/204) entscheiden. Die Lizenzübersicht [#207](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/207) separat prüfen, derzeit ohne Meilenstein.

Erst nach ausdrücklicher Freigabe das stabile Release auslösen. Anschliessend alle drei öffentlichen Tags, Digests und den zur Version passenden Compose-Download mit einem sauberen System prüfen. [#287](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/287), [#289](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/289) und [#201](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/201) erst nach dem jeweiligen realen Nachweis abschliessen.

## [0.11.0 – Abschliessende Infrastruktur- und Dauertests](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/milestone/15)

12 offene Issues. Die fünf Infrastrukturtests bleiben am Schluss. Für die Reihenfolge gilt die NAS-Auswertung vor dem VPS-Vergleich.

1. **Live-Studio vorbereiten.** Anleitung [#128](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/128), Jingle-Ablage [#264](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/264) und Standardansagen mit Musikabsenkung [#265](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/265) am Testsender prüfen.
2. **Live übernehmen und zurückschalten.** Mixxx [#71](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/71), VirtualDJ [#72](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/72), spontane Übernahme [#261](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/261) und geplante Fremdstreams [#251](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/251) mit Ansagen, Abbruch und Rückkehr ins Programm testen.
3. **Zielhardware vergleichen.** Für [#198](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/198) Hörvergleich, Mixversatz, CPU und Speicher erfassen. Für [#197](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/197) auf zwei Geräten den Controller trennen und das Pufferende simulieren.
4. **NAS und Dauerbetrieb messen.** Für [#196](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/196) DS918+ und DS1817+ mit gleichen Medien vergleichen. Auf dem geeigneteren NAS 72 Stunden mit mindestens zehn Hörern durchführen, davon 48 Stunden ohne Core und Arbeitsrechner. Für [#67](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/67) separat 48 Stunden ohne Neustart mit durchgehend mindestens 48 Stunden Reserve belegen.
5. **VPS entscheiden.** Erst nach Auswertung der NAS-Messungen für [#180](https://github.com/MarkusKeller8200/markussxch-musicx-streaming/issues/180) unter Ziellast 48 Stunden messen und über einen separaten Sender entscheiden.

Für jeden Messlauf Softwarestand, Zeitraum, Last, Ausfälle und Ergebnis festhalten. Keine privaten Netzwerkdaten oder Zugangsdaten veröffentlichen. Die Termine richten sich nach verfügbarer Hardware und abgeschlossenen Prüfungen.
