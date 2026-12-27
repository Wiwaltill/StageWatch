# Abnahme vor der Karnevalsproduktion

Softwaretests und simulierte API-Antworten ersetzen keine Abnahme im Showaufbau. Folgende Punkte sind offen. Ausfälle nur in einer abgestimmten Probe herbeiführen.

- [ ] Im isolierten Techniknetz Zugriff von Mac und iPad prüfen. Keine Anmeldung oder TLS in 0.2.0. Nur vertrauenswürdige Teilnehmer zulassen.
- [ ] VLANs, Switch-Ports und lokale Quelladressen mit Netzwerkplan vergleichen. Referenz zuerst normal, dann bei unterbrochenem Routing und bei einzelnem Gerätedefekt prüfen. ICMP-Filter ausschließen.
- [ ] Companion-Version, HTTP-Freigabe, Statusklassen, reale Variablennamen und Surface-IDs bestätigen. Alle vier Decks einzeln über USB und Docks trennen. Token-Rechte und Ablehnung bei falscher Freigabe prüfen.
- [ ] Beide Sony-Kameras ausschließlich über Companion betreiben. Aufnahme, Zeitbasis, Akkustand, externe Versorgung, Kartenschacht, Temperaturanzeigen und Datenalter mit Companion vergleichen. Keine Überhitzung provozieren. Verbindung und Wiederanlauf prüfen.
- [ ] Hisense mit Standby, HDMI-Wechsel, fehlender Quelle, getrenntem MQTT und gezogenem Bildkabel prüfen. Erwartet wird kein positives Signal allein durch die Eingangswahl.
- [ ] Drei iPads und Apple TV anhand der tatsächlichen IDs zuordnen. Online, Offline, Intervall und Reload-Hinweis gegen Show-Timer prüfen. Keine Showdaten im WebSocket.
- [ ] Alle fünf Decoder gegen die drei geplanten Quellen abgleichen. Bild und Timecode am Ziel manuell prüfen, solange keine bestätigten Messwerte vorliegen.
- [ ] Mac unter paralleler Last von QLab, Show-Timer, Wireless Workbench, Companion, SuperTimeCode Converter und NDI-Multiview über eine volle Probendauer vergleichen. CPU, Speicher, Netzlast, Prüfalter, Audioaussetzer, Frameverluste und Cue-Timing mit und ohne StageWatch protokollieren. Bei Beeinträchtigung StageWatch stoppen.
- [ ] WebSocket-Ausfall, Serverneustart, Sicherung und Wiederherstellung auf Ersatzgerät sowie manuelle Rückfallebene testen. Abnahme durch die technische Leitung dokumentieren.
- [ ] Aufbau → Systemcheck → Einlass → Show → Pause → Show → Showende → Abbau mit zwei Browsern und am iPad durchspielen. Übergangszeiten, aktuelle Messwerte, Folgefehler, Quittierungen und Neustart überprüfen.
- [ ] Akustische Ausgabe ausschließlich nach Prüfung des Audio-Routings aktivieren. PDF-Protokoll und Wiederholung ohne alte Bestätigungen kontrollieren.
