# Übergabe StageWatch

- Entwicklungsbranch **development/1.0-rc**, Basis main bei 4f14aa7. [Ursprünglicher Masterauftrag](MASTER_DEVELOPMENT_TASK.md) · [Plan](DEVELOPMENT_PLAN.md) · [Paketstände](IMPLEMENTATION_STATUS.md)
- Aktueller Entwicklungsstand: 1.0.0-rc.1 auf development/1.0-rc, Paketnachweise siehe IMPLEMENTATION_STATUS.md
- Zuletzt abgeschlossene Aufgabe: Kandidatenversion für die Abnahme nach 112 Tests und erfolgreichem Frontend-Build
- Aktuell bearbeitete Aufgabe: Paket und CI kontrollieren, Pull Request und Abschlussbericht erstellen
- Konkret nächste Schritte: Paket und CI kontrollieren, Pull Request und Abschlussbericht erstellen umsetzen, fokussierte Tests und Gesamtregression durchführen; folgende offene Pakete gemäß DEVELOPMENT_PLAN.md abarbeiten.
- Offene Fehler: Siehe KNOWN_LIMITATIONS.md und Hinweise in den Paketdokumenten.
- Ausstehende Tests: CI des letzten Pushs, Lastlauf, Browser und Hardwareabnahme laut HARDWARE_VALIDATION.md
- Blockierte Funktionen: Keine stabile Freigabe, Testbuild ad hoc, Mac-CI und Hardwareabnahme offen

## Sitzung fortsetzen

1. AGENTS.md und obige Dokumente lesen. Mit git status -sb und git log -12 prüfen, welche Arbeiten seit dieser Übergabe hinzugekommen sind. Keine vorhandenen Änderungen zurücksetzen.
2. Python-Umgebung gemäß README einrichten, npm ci im frontend. Backend mit python -m pytest -q testen, im frontend npm run build ausführen. Für lokale Versuche STAGEWATCH_DB auf eine temporäre Datei setzen. Produktivdaten und Geheimnisse niemals einchecken.
3. Je Integration getrennt committen, den Paketstand und diese Datei aktualisieren und auf den Entwicklungsbranch pushen. CI prüfen. Kein Force-Push, kein öffentliches Release. Hardware-Abnahme und ausdrückliche Freigabe sind Voraussetzung für 1.0.0.
