# Recording und Bildmischer

## Einrichtung und Aussagekraft

1. Für den ATEM 2 M/E Constellation HD **ATEM**, für den ATEM SDI Pro ISO **ATEM ISO** wählen. Die IPv4-Adresse direkt eintragen oder vor der Show **Automatische Einrichtung starten**. Für den Import den Companion-Server und unter **Companion-Surfaces** einen Lesetoken für Surfaces und Verbindungen hinterlegen. Die Vorlagen erkennen `atem_constellation_2me` und `atem_sdi_pro_iso` oder ein bereits zugeordnetes Label. Nur eindeutige aktive bmd-atem-Einträge mit fester IPv4-Adresse werden übernommen. Bestehende IPs bleiben erhalten. Bei Bonjour, fehlendem Zugriff oder unklarer Zuordnung die IP manuell setzen. Alte zusätzliche Modulprüfungen und Companion-Abhängigkeiten prüfen. Für beide Alpha 7 IV weiterhin **Sony** mit passendem Companion-Label verwenden.
2. In der Matrix je Phase „Aufnahme läuft“ bzw. „Aufnahme beendet“ wählen. Die Recording-Seite zählt alle Geräte mit aktuellem REC-Soll. Fehlende, alte, in Wartung befindliche oder unbestätigte Messungen erfüllen das Soll nicht. Bei fehlendem Start und bei einem Stopp während des Sollzeitraums greift dieselbe Phasenregel. Im Standby entsteht dadurch kein dauerhafter Stoppalarm.
3. Am ISO optional das erwartete Volume und die Restzeitschwelle setzen (Standard 10 Minuten). Ein anderer oder verschwundener Name kann auf einen Wechsel oder Verlust der SSD hinweisen. Ohne Sollnamen gilt der Vergleich erst nach einem benannten Volume im laufenden Prozess. Ein leerer Name allein beweist keinen Hardwaredefekt. Eine Restzeitanzeige von null Sekunden ist ein Fehlerhinweis. Die Warnschwelle und ein aufgetretener Gerätefehler sind auch auf der Recording-Seite sichtbar.

## Direkte Messwerte

Pro aktiver Zieladresse hält der Server eine ATEM-Sitzung über UDP 9910. Sie benötigt einen freien Clientplatz. Gesendet werden nur Verbindungsaufbau und Empfangsbestätigungen. Nach vollständigem Initialzustand aktualisieren Ereignisse die Eingangsbezeichnungen, Programm und Vorschau (beim Constellation beide M/E). Die Auswahl bestätigt kein Videosignal. Bei einer Lücke oder drei Sekunden ohne neue Pakete verwirft der Adapter den Zustand und verbindet sich bei der nächsten Prüfung neu. Bei Wartung oder Deaktivierung aller zugehörigen Prüfungen schließt er die Sitzung.

Der SDI Pro ISO liefert je nach Firmware globales REC, Aufnahmedauer, Restzeit, Arbeitsvolume, Datenträgerstatus und ISO-Modus. Während des Stoppens bleibt REC unbekannt. Die Dauer wird nur bei einer Meldung des Mischers angezeigt. Keine aktive Abfrage über Steuerbefehle. Weder ISO-Modus noch globales REC belegen vier intakte Dateien.

Bei Sony zählt der letzte Kamerawert (`last_update`). Das Modul beginnt seinen geschätzten Zähler nur beim beobachteten Übergang in REC. Eine laufende Aufnahme beim Verbinden kann ohne Dauer und Start angezeigt werden. Die Restzeit bezieht sich auf den im Modul überwachten Slot, bei „both“ auf das Minimum beider Slots. Eine laufende Anforderung ist keine Bestätigung.

## Abnahme vor Produktion

Automatisiert mit einem simulierten ATEM-Datagrammen geprüft, siehe `tests/test_recording.py`. Am echten Gerät mit einem zweiten Beobachter vergleichen. M/E 1 und 2, nicht belegten Eingang, gleichzeitige Bedienverbindungen, REC-Start, Stopp im Sollzeitraum, fehlende SSD vor dem Start, Restzeit und Ausfall des Mischers, Wiederverbindung und Weiterbetrieb ohne Companion protokollieren. Keinen Datenträger während einer Aufnahme trennen. Aufnahmequalität und Vollständigkeit jeder ISO-Datei separat prüfen. Für Sony eine erneute Verbindung bei laufendem REC und die Meldung beider Slots verifizieren. Hardwareabnahme offen.
