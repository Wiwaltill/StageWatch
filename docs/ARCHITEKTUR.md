# StageWatch im Überblick

Der Haupt-Mac betreibt genau einen Uvicorn-Prozess. Swift startet in der Menüleisten-App den gebündelten Prozess und überwacht dessen Status über eine lokale Pipe. Beim Quellstart übernimmt das Terminal den Start. FastAPI liefert die gebauten React-Dateien und die API unter demselben Ursprung. SQLite bleibt auf dem Server. Browser und iPad benötigen keine direkte Verbindung zu den Geräten.

## Datenfluss

1. Beim Start führt backend/main.py die Migrationen nach einer SQLite-Sicherung aus. Version 2 führte Produktionsnetze und Listen von Prüfungen und Abhängigkeiten ein, Version 3 Phasen und Prüfläufe, Version 4 Freigabezustand, Einstellungen und Audit. Die ergänzenden Tabellen für Konten, Sicherungen und Hostdaten entstehen beim Start. Vorhandene reale Bestände vor Schema 4 starten als Entwurf. Die Demo verwendet nur simulierte Geräteprüfungen. Lokale Systemdaten des Macs sind davon unabhängig.
2. Die Planung wählt nur aktive Produktionen. Für reale Objekte ist der Adapter Demo ausgeschlossen. Bei Konfigurationswechsel werden laufende Jobs verworfen, die Revision erhöht und passive Quellen neu abgeglichen. Der Server arbeitet auch ohne Browser. Die Demo verwendet ausschließlich Demo-Prüfungen. Während der Wartung laufen keine Geräteprüfungen.
3. Der Scheduler prüft alle 500 ms die Fälligkeit. Höchstens 20 Gerätejobs laufen gleichzeitig. Gemeinsame Ping-, TCP- und HTTP-Transporte haben acht Plätze. Einige Protokolladapter setzen eigene Limits. GET-Aufrufe desselben Batches teilen Antworten. Ein Adapter hat maximal zwölf Sekunden, untergeordnete Transporte kürzere Fristen. Die normale Pause beträgt fünf Sekunden nach Abschluss. Bei wiederholten Abruffehlern steigt sie auf zehn und zwanzig Sekunden. Ausnahmen bleiben auf den betroffenen Adapter begrenzt. Ergebnisse aus überholten Revisionen werden verworfen.
4. backend/telemetry.py trennt Netzwerk, Kommunikation, Betrieb und Signal. Nach dreißig Sekunden oder bei Zeitstempeln in der Zukunft sind Daten veraltet. Grün erfordert positive Nachweise für alle erforderlichen Dimensionen. Wartung, Fehler und fehlende Nachweise bleiben unterscheidbar. Abhängigkeiten und VLAN-Referenzen liefern vermutete Ursachen. Quittierung verändert keinen Messwert.
5. backend/phases.py bewertet das Phasensoll unabhängig von der technischen Diagnose jede Sekunde. Es verknüpft Objekt-, Gewerk- und Phasenregeln mit Übergangszeit, Verzögerung, Eskalation und Rückkehr. Laufende Verzögerungen beginnen nach Serverneustart neu. SQLite speichert Störungen, Phasenwechsel, Checklisten und Prüfläufe. Ein abgeschlossener Check ist unveränderlich. Das PDF wird aus seinem Snapshot generiert.
6. Der WebSocket sendet anfänglich einen vollständigen Stand, danach die geänderten Zustandsbereiche und einen sekündlichen Puls für Verbindungs- und Schleifenstatus. Bis zu vier serialisierte Antworten liegen im Kurzzeitcache. Jeder Client verwirft den Live-Status bei fehlender Aktualisierung. Nach Wiederverbindung beginnt die Übertragung mit einem neuen vollständigen Stand.
7. Konten, Sitzungen und Rollengrenzen liegen in backend/access.py. Die Browserfreigabe für akustische Alarme ist lokal. Globale Quittierungen sind serverseitig. backend/diagnostics.py erzeugt nur aus ausgewählten Feldern einen Diagnoseexport. Der ZIP-Export enthält keine Rohdaten.

## Adapter ergänzen

Ein Modul unter backend mit CHECKS und einer asynchronen Funktion probe(name, d, c, batch) definieren. Ergebnis mit telemetry.sample erzeugen, nur nachgewiesene Dimensionen setzen und die Messzeit der Quelle berücksichtigen. Optionale Funktionen install(app) und reconcile(items) registrieren API-Lesewege bzw. schließen unbenutzte passive Quellen. Registrierung in backend/extensions.py, Voraussetzungen in telemetry.enabled und Phasenfähigkeiten in phases.capabilities ergänzen. Für neue Endpunkte die Rollen in access.py prüfen. Die JSON-Optionen im Geräteeditor und die Positivliste des Transfers gleichzeitig anpassen. Geheimnisse gehören in geschützte lokale Profile.

Bei jedem neuen Protokoll die tatsächlich unterstützte Version und dokumentierte Leseoperation belegen, simulierte Antworten und Fehlerfälle testen, UI und Geräteprüfblatt ergänzen. Keine Abfrage darf eine Tastenaktion, Wiedergabe, Aufnahme, Schaltung oder zusätzliche NDI-Videoverbindung auslösen. Keine blockierenden SDK-Funktionen im Event-Loop.

## Betrieb und nächste Arbeiten

[Entscheidungen](ARCHITECTURE_DECISIONS.md) · [API](API.md) · [Testaufbau](LASTTEST.md) · [Letzte Übergabe](RESUME.md) · [Entwicklungsplan](DEVELOPMENT_PLAN.md) · [Hardwareprotokoll](HARDWARE_VALIDATION.md)

Vor einer stabilen Version vollständige Generalprobe, mehrstündige Lastmessung, Prüfung von Energiemanagement und iPad sowie ausdrückliche Freigabe der technischen Leitung einholen.
