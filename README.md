# MusiCX Streaming

Dieser Teil von MusiCX soll auch dann Radio ausstrahlen, wenn die Programmplanung vorübergehend ausfällt. Dafür hält der Server Musik, freigegebene Beiträge und einen rollierenden Sendeplan lokal bereit.

**Konzeptstand v0.1 · 21.12.2026**  
Die Dokumente beschreiben den geplanten Betrieb. Deployment und Ausspielung sind noch nicht implementiert.

[Projektseite](https://markuskeller8200.github.io/markussxch-musicx-streaming/) · [Repository-Einstellungen](https://markuskeller8200.github.io/markussxch-musicx-streaming/einstellungen.html)

## Einstieg

- [Streamingkonzept und Speicherbudget](docs/KONZEPT.md)
- [Betrieb, Störungen und Abnahmetests](docs/BETRIEB.md)
- [Gemeinsame Schnittstelle im Hauptprojekt](https://github.com/MarkusKeller8200/markussxch-musicx/blob/main/docs/SCHNITTSTELLEN.md)
- [Beispielplan für den Integrationstest](https://github.com/MarkusKeller8200/markussxch-musicx/blob/main/examples/sendeplan.json)

[Core](https://github.com/MarkusKeller8200/markussxch-musicx) plant das Programm. Der Streamingserver prüft, aktiviert und protokolliert die Ausspielung. Originale werden in [TagStudioSX](https://github.com/MarkusKeller8200/markussxch-tagstudio) gepflegt. Musik, Backups und Zugangsdaten gehören nicht ins Repository.
