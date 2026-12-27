# Entwicklungsplan 0.4 bis 1.0

Verbindlich ist der [unveränderte Auftrag](MASTER_DEVELOPMENT_TASK.md). Ausgangspunkt 4f14aa7, Zweig development/1.0-rc. Die Paketnummern sind Arbeitsbereiche. Abhängige Integrationen werden einzeln eingebunden und separat committet.

1. Abfragen auf aktive Produktionen begrenzen. Danach Alarmdarstellung und akustische Freigabe (0.4).
2. System und Verläufe (0.5), Switches und Topologie (0.6), Recording (0.7), Decoder (0.8), Licht und Zeit (0.9), Funk und Ton (0.10).
3. Rechte, Sicherung, Export und Überwachung der Prüfschleife (0.11). Standalone-Build (0.12), Navigation und Monitorbetrieb (0.13).
4. Belastung und Ausfälle (0.14), Regression, Abnahmeunterlagen und Kandidatenprüfung. Keine stabile Version ohne Freigabe.

Pro Paket Tests mit ephemeren Daten, TypeScript und Build, anschließend Status und Übergabe aktualisieren. Geräte nur lesend nach expliziter Aktivierung. Keine Übernahme von Zugangsdaten ins Repository.
