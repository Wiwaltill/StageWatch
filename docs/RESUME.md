# Übergabe StageWatch

- Entwicklungsbranch **development/1.0-rc**, Basis main bei 4f14aa7. [Ursprünglicher Masterauftrag](MASTER_DEVELOPMENT_TASK.md) · [Plan](DEVELOPMENT_PLAN.md) · [Paketstände](IMPLEMENTATION_STATUS.md)
- Aktueller Entwicklungsstand: 0.12.0 auf development/1.0-rc, Paketnachweise siehe IMPLEMENTATION_STATUS.md
- Zuletzt abgeschlossene Aufgabe: Native arm64-Menüleiste, gebündelter Server, DMG- und ZIP-Build samt Smoke-Test
- Aktuell bearbeitete Aufgabe: Selbstüberwachung, Diagnose, Konfigurationstransfer
- Konkret nächste Schritte: Selbstüberwachung, Diagnose, Konfigurationstransfer umsetzen, fokussierte Tests und Gesamtregression durchführen; folgende offene Pakete gemäß DEVELOPMENT_PLAN.md abarbeiten.
- Offene Fehler: Siehe KNOWN_LIMITATIONS.md und Hinweise in den Paketdokumenten.
- Ausstehende Tests: CI des letzten Pushs, Lastlauf, Browser und Hardwareabnahme laut HARDWARE_VALIDATION.md
- Blockierte Funktionen: Developer ID, Notarisierung, GUI-App-Start auf zweitem Mac und LAN-Abnahme offen

## Sitzung fortsetzen

1. AGENTS.md und obige Dokumente lesen. Mit git status -sb und git log -12 prüfen, welche Arbeiten seit dieser Übergabe hinzugekommen sind. Keine vorhandenen Änderungen zurücksetzen.
2. Python-Umgebung gemäß README einrichten, npm ci im frontend. Backend mit python -m pytest -q testen, im frontend npm run build ausführen. Für lokale Versuche STAGEWATCH_DB auf eine temporäre Datei setzen. Produktivdaten und Geheimnisse niemals einchecken.
3. Je Integration getrennt committen, den Paketstand und diese Datei aktualisieren und auf den Entwicklungsbranch pushen. CI prüfen. Kein Force-Push, kein öffentliches Release. Hardware-Abnahme und ausdrückliche Freigabe sind Voraussetzung für 1.0.0.
