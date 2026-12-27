# Recording und Bildmischer · 0.7.0

## Einrichtung und Aussagekraft

1. Im Produktionsprofil den vorhandenen Companion-Server angeben. In der Geräteverwaltung das exakte Instanzlabel zuordnen und für den ATEM 2 M/E Constellation HD die Prüfung **ATEM**, für den ATEM SDI Pro ISO **ATEM ISO**, für beide Alpha 7 IV jeweils **Sony** wählen. Frühere generische Modulprüfungen auf überlappende Variablen überprüfen.
2. In der Matrix je Phase „Aufnahme läuft“ bzw. „Aufnahme beendet“ wählen. Die Recording-Seite zählt alle Geräte mit aktuellem REC-Soll. Fehlende, alte, in Wartung befindliche oder unbestätigte Messungen erfüllen das Soll nicht. Bei fehlendem Start und bei einem Stopp während des Sollzeitraums greift dieselbe Phasenregel. Im Standby entsteht dadurch kein dauerhafter Stoppalarm.
3. Am ISO optional das erwartete Volume und die Restzeitschwelle setzen (Standard 10 Minuten). Ein anderer oder verschwundener Name kann auf einen Wechsel oder Verlust der SSD hinweisen. Ohne Sollnamen gilt der Vergleich erst nach einem benannten Volume im laufenden Prozess. Ein leerer Name allein beweist keinen Hardwaredefekt. Eine Restzeitanzeige von null Sekunden ist ein Fehlerhinweis. Die Warnschwelle und ein aufgetretener Gerätefehler sind auch auf der Recording-Seite sichtbar.

StageWatch liest ausschließlich die existierende Companion-Verbindung per HTTP-GET. Eine zweite Sony-Sitzung ist ausgeschlossen. [Sofie ATEM Connection](https://github.com/Sofie-Automation/sofie-atem-connection) ist eine Node-Bibliothek für eine eigene ATEM-Sitzung. Sie ist bereits Bestandteil des [Companion-Moduls bmd-atem](https://github.com/bitfocus/companion-module-bmd-atem). Eine zusätzliche Verbindung würde einen weiteren Client neben Companion und ATEM Software Control erfordern. Daher nutzt StageWatch den Moduldatenbestand. Der Zeitstempel beim ATEM ist die Abrufzeit am Companion. Das Alter der internen ATEM-Werte lässt sich daraus nicht bestimmen. Eine separate Netzwerkprüfung bleibt unabhängig.

## Geprüfte Zuordnungen

Lokal gelesen wurden die Variablendefinition und Wertbildung des installierten bmd-atem 4.5.0 sowie die Sony-Modulquellen unter `../companion-module-sony-alpha/src/main.ts` und `timer.ts` und die installierte Version 0.1.0-rc.1.

| StageWatch | bmd-atem 4.5.0 | Bedeutung |
| --- | --- | --- |
| program, preview | pgm1_input, pvw1_input | Bezeichnung der Auswahl M/E 1 |
| program2, preview2 | pgm2_input, pvw2_input | M/E 2 beim Constellation |
| recording | record_active | Globaler REC-Zustand |
| recording_time | record_duration_hms | Dauer, daraus berechnete Startzeit nur Schätzung |
| remaining_time_seconds | record_remaining_seconds | Gemeldete Restdauer |
| volume | record_disk_volume | Name des ersten Arbeitsvolumes |

Im Modul bedeutet `record_active=false` auch „Zustand nicht vorhanden“. Daher wird „inaktiv“ nur bei gleichzeitig numerischer Restdauer gewertet. Der Adapter bestätigt weder den erfolgreichen Dateischluss noch die vier ISO-Dateien. Die M/E-Auswahl liefert keinen Signalnachweis. Ein verbundener Companion allein belegt weder Netzwerkzustand noch Aufnahmebereitschaft.

Weitere Variablen nur bei tatsächlich vorhandener passender Quelle manuell zuordnen. Optional sind `model`, `format`, `free_bytes`, `disk_status` und die streng booleschen Werte `disk_connected`, `disk_error`, `recording_error`, `iso_enabled` (true/false). Im geprüften Modul fehlen entsprechende direkte Variablen. ISO-Feedback allein ist keine lesbare Variable. Positive Fehlermeldungen oder eine ausdrücklich getrennte SSD erzeugen einen Fehler. Keine Rückschlüsse auf Datenträgertyp, freien Speicher oder Kamerasynchronität ziehen.

Bei Sony zählt der letzte Kamerawert (`last_update`). Das Modul beginnt seinen geschätzten Zähler nur beim beobachteten Übergang in REC. Eine laufende Aufnahme beim Verbinden kann ohne Dauer und Start angezeigt werden. Die Restzeit bezieht sich auf den im Modul überwachten Slot, bei „both“ auf das Minimum beider Slots. Eine laufende Anforderung ist keine Bestätigung.

## Abnahme vor Produktion

Automatisiert mit einem simulierten HTTP-Transport geprüft, siehe `tests/test_recording.py`. Am echten Gerät mit einem zweiten Beobachter vergleichen. M/E 1 und 2, nicht belegten Eingang, gleichzeitige Bedienverbindungen, REC-Start, Stopp im Sollzeitraum, fehlende SSD vor dem Start, Restzeit und Trennung bzw. Wiederkehr von Companion protokollieren. Keinen Datenträger während einer Aufnahme trennen. Aufnahmequalität und Vollständigkeit jeder ISO-Datei separat prüfen. Für Sony eine erneute Verbindung bei laufendem REC und die Meldung beider Slots verifizieren. Hardwareabnahme offen.
