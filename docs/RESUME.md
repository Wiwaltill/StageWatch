# Übergabe StageWatch

- Entwicklungsbranch **development/1.0-rc**, Basis main bei 4f14aa7. [Ursprünglicher Masterauftrag](MASTER_DEVELOPMENT_TASK.md) · [Plan](DEVELOPMENT_PLAN.md) · [Paketstände](IMPLEMENTATION_STATUS.md)
- Aktueller Entwicklungsstand: 0.3.0 analysiert, Masterauftrag bytegleich gesichert. Keine offenen GitHub-Issues gefunden.
- Zuletzt abgeschlossene Aufgabe: Bestandsaufnahme und Entwicklungsbranch
- Aktuell bearbeitete Aufgabe: 0.4 Produktionsfreigabe und Alarmierung
- Konkret nächste Schritte: Migration ergänzen, Inaktivität und Demo-Isolation testen, Alarmdialog und Audiofreigabe einbinden.
- Offene Fehler: 0.3 fragt gespeicherte Produktionen ohne separates Aktivierungsflag ab.
- Ausstehende Tests: Regression, Geräteadapter, Last, UI, Paketierung und CI
- Blockierte Funktionen: Hardwarefreigabe, Apple-Notarisierung ohne Zertifikate

## Sitzung fortsetzen

1. AGENTS.md und obige Dokumente lesen. Mit git status -sb und git log -12 prüfen, welche Arbeiten seit dieser Übergabe hinzugekommen sind. Keine vorhandenen Änderungen zurücksetzen.
2. Python-Umgebung gemäß README einrichten, npm ci im frontend. Backend mit python -m pytest -q testen, im frontend npm run build ausführen. Für lokale Versuche STAGEWATCH_DB auf eine temporäre Datei setzen. Produktivdaten und Geheimnisse niemals einchecken.
3. Je Integration getrennt committen, den Paketstand und diese Datei aktualisieren und auf den Entwicklungsbranch pushen. CI prüfen. Kein Force-Push, kein öffentliches Release. Hardware-Abnahme und ausdrückliche Freigabe sind Voraussetzung für 1.0.0.
