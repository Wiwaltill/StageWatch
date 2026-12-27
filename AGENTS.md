# StageWatch 0.3.0

Deutsche FOH-Oberfläche, offline auf Apple Silicon. Vor Änderungen README.md, CHANGELOG.md, docs/ARCHITEKTUR.md, docs/SCHNITTSTELLEN.md und docs/ABNAHME.md und docs/BENUTZERANLEITUNG.md lesen. Keine externen Laufzeitressourcen oder Telemetrie einführen.

- backend/main.py besitzt SQLite, FastAPI-Lebenszyklus, Prüfungen, HTTP-Schreibzugriffe und /ws. Nur ein Worker. /ws?v=2 sendet partielle Zustände. Frontend muss ausgelassene Felder behalten.
- backend/inventory.py enthält Modelle, Migration und die Vorlage mit 46 Objekten. Schemaversion 3 nur mit getesteter Migration und Sicherung erhöhen. Keine erfundenen IPs oder Messwerte. Demo und reale Produktionen trennen.
- backend/adapters.py enthält Ping, TCP und Demo. backend/telemetry.py bündelt HTTP-Abrufe, trennt Messdimensionen und prüft das Alter. Keine blockierenden SDK-Aufrufe im Event Loop. Steuerbefehle und direkte Sony- oder Hisense-Zugriffe sind ausgeschlossen. Niemals zusätzliche NDI-Streams zum Monitoring öffnen.
- frontend/src/main.tsx und style.css enthalten die React-Oberfläche. Typen mit Backend abgleichen. Messwerte und ihr Alter verständlich ausweisen.
- Tests in tests/ mit temporärer Datenbank und kontrollierten Adaptern. Vor jedem Push Python-Tests und Frontend-Build laut README ausführen. Für visuelle Änderungen Browser prüfen. CI läuft bei Push und Pull Request.
- Änderungen in CHANGELOG.md nachführen. Keine Datenbanken, generierten Builds, Schlüssel oder Zugangsdaten einchecken. Referenzprojekte nur lesen.
- Abnahme mit Hardware, Lasttest, Zugriffsschutz und DMG sind offen. Keine Einsatzfreigabe aus der Demo ableiten.

- backend/phases.py trennt die technische Telemetrie vom Phasensoll und besitzt Migration 3. backend/reports.py erzeugt lokale PDF-Protokolle aus gespeicherten Prüfdaten. Keine laufenden Daten in historische Berichte übernehmen.
- frontend/src/Operations.tsx und operations.css enthalten Phasen, Matrix und Systemcheck. Änderungen revisionsgesichert speichern. Nie Demo-Szenarien in realen Produktionen aktivieren. Keine externen Steuerzugriffe oder automatischen Aktionen beim Phasenwechsel.
- tests/test_operations.py prüft Migration, parallele Clients, Neustart, Vererbung, Alarmverhalten, Prüfhistorie, PDF und reale Companion-Statuskategorien mit simulierten Antworten.

Ab 0.4 vor Arbeitsbeginn docs/RESUME.md und docs/MASTER_DEVELOPMENT_TASK.md lesen. Pro Integration oder Version getrennt committen. Nach jedem Arbeitspaket docs/IMPLEMENTATION_STATUS.md und docs/RESUME.md aktualisieren.
