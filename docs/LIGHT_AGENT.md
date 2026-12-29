# StageWatch Agent für den Licht-Mac

Lokaler Testbuild 0.1.0 für macOS 13 oder neuer auf Apple Silicon und Intel. Ad hoc signiert, ohne Apple-Notarisierung. Gatekeeper kann den Start blockieren. Schutzfunktionen eingeschaltet lassen. Die Installation ist auf dem Licht-Mac manuell durchzuführen.

## Einrichtung

1. DMG öffnen, StageWatch Agent nach Programme ziehen, von dort starten. Bei Bedarf lokalen Netzwerkzugriff für diese App erlauben.
2. grandMA3 onPC starten und unter **App** den richtigen laufenden Prozess auswählen. Bei mehreren Versionen die Auswahl prüfen. Die Zuordnung bleibt über den Bundle-Identifier oder ersatzweise den Pfad erhalten. Andere Anwendungen mit derselben Bundle-ID sind nicht unterscheidbar.
3. Unter **USB-Gerät** den DMX-Key auswählen. Wenn unklar, außerhalb des Showbetriebs die Liste mit und ohne Key vergleichen. Ohne Seriennummer ist die Zuordnung modellbezogen. Mehrere identische Treffer werden als unbekannt behandelt.
4. Die private IPv4-Adresse des StageWatch-Servers im Lichtnetz eingeben und **Senden** wählen. Optional **Bei der Anmeldung starten** einschalten. Das Schließen des Fensters lässt die Menüleisten-App weiterlaufen. **Stoppen** deaktiviert den Versand auch nach Neustart.
5. In StageWatch unter **Produktion → Geräte** für grandMA3 onPC die Prüfung **Agent · grandMA3** und für den Key **Agent · DMX-Key** auswählen. Jeweils die Sender-IP des Licht-Macs und die lokale Empfangs-IP des Servers eintragen. Der Server lauscht in aktiven realen Produktionen für diese Prüfungen auf UDP 9031. IP-Wechsel auf beiden Seiten prüfen. Keine Portweiterleitung.
6. Unter **Monitoring → Licht und Timecode** beide Anzeigen prüfen. Ohne Lua entfallen Cue und Sequenz. Für die Statusprüfung sind weder OSC noch ein Plugin erforderlich.

## Grenzen und Abnahme

Nur in einem vertrauenswürdigen, isolierten Techniknetz einsetzen. UDP ist unauthentifiziert und unverschlüsselt. Die Quell-IP dient als Filter und kann gefälscht werden. Die App empfängt keine Steuerbefehle. Keine Verbindung zu grandMA3, keine USB-Kommandos. App-Auswahl und USB-Kennung einschließlich verfügbarer Seriennummer bleiben in den lokalen Benutzereinstellungen. Der Agent liest NSWorkspace und die IOKit-Registry. Er meldet weder die Reaktionsfähigkeit der Software noch Lizenz, Parameterfreigabe, DMX-Ausgabe oder Signalqualität.

Alle zwei Sekunden ein Datagramm mit acht ASCII-Bytes im Format `SWA1:1:0`. Zuerst Anwendung, dann USB. 1 = vorhanden, 0 = fehlt, ? = unbekannt. Keine Empfangsbestätigung. Bei sieben Sekunden ohne gültiges Paket verwirft der Empfänger die Bestätigung bei der nächsten Auswertung. Schlafmodus, Netzwechsel und Paketverlust können den Empfang unterbrechen. Bei unklarer Zuordnung keine grüne Bestätigung. Phasenregeln bestimmen die Alarmierung.

Vor der Show auf einem Testsystem beide Ausfälle getrennt prüfen, Versand stoppen und Wiederanlauf, Autostart, Firewall sowie Hintergrundbetrieb über die geplante Showdauer testen. Vor einem Update den alten Agenten regulär beenden und Anmeldeobjekt erneut prüfen.

## Build

Auf macOS mit Xcode Command Line Tools und der Python-Projektumgebung `bash macos/agent/build.sh` ausführen. Erstellt unter `dist/agent.*/` die DMG und prüft das Protokoll einschließlich eines Loopback-Durchlaufs von Swift zu Python. Testsender mit Loopback-Freigabe sind nicht im Paket.
