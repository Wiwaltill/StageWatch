# StageWatch

Deutsche Bedienoberfläche für FOH, offline auf Apple Silicon. Vor Änderungen README.md und docs/ARCHITEKTUR.md lesen. Keine externen Laufzeitressourcen oder Telemetrie einführen.

- backend/main.py besitzt SQLite, FastAPI-Lebenszyklus, Prüfungen, HTTP-Schreibzugriffe und /ws. Nur einen Worker einsetzen. Datenbankänderungen künftig mit Migration und Sicherung testen.
- backend/adapters.py enthält die Adapterregistrierung. Neue asynchrone Funktion mit Geräte-Dictionary als Parameter schreiben und in ADAPTERS registrieren. Reading liefert network, communication und operation mit ok, warning, error oder unknown. Fehlende Evidenz bleibt unknown. Keine blockierenden SDK-Aufrufe im Event Loop. Demo und reale Geräte strikt trennen.
- frontend/src/main.tsx und style.css enthalten React-Oberfläche und responsive Gestaltung. Typen mit Backend abgleichen. Status zusätzlich in Text anzeigen.
- Tests in tests/ mit temporärer Datenbank und kontrollierten Adaptern. Vor jedem Push Python-Tests und Frontend-Build laut README ausführen. Für visuelle Änderungen Browser prüfen. CI läuft bei Push und Pull Request.
- Änderungen in CHANGELOG.md nachführen. Keine lokalen Datenbanken, generierten Builds, Schlüssel oder Zugangsdaten einchecken.
- Noch offen sind Geräteinventar, Herstellerprotokolle, Anmeldung, Last- und Ausfalltests sowie DMG. Keine Einsatzfreigabe aus der Demo ableiten.
