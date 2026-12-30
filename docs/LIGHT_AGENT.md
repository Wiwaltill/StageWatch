# StageWatch Agent für den Licht-Mac

Lokaler Testbuild 0.7.0 für macOS 13 oder neuer auf Apple Silicon und Intel. Ad hoc signiert, ohne Apple-Notarisierung. Gatekeeper kann den Start blockieren. Schutzfunktionen eingeschaltet lassen. Die Installation ist auf dem Licht-Mac manuell durchzuführen.

## Einrichtung

1. DMG öffnen, StageWatch Agent nach Programme ziehen, von dort starten. Bei Bedarf lokalen Netzwerkzugriff für diese App erlauben.
2. grandMA3 onPC starten und unter **App** den richtigen laufenden Prozess auswählen. Bei mehreren Versionen die Auswahl prüfen. Die Zuordnung bleibt über den Bundle-Identifier oder ersatzweise den Pfad erhalten. Andere Anwendungen mit derselben Bundle-ID sind nicht unterscheidbar.
3. Unter **USB-Gerät** den DMX-Key auswählen. Wenn unklar, außerhalb des Showbetriebs die Liste mit und ohne Key vergleichen. Ohne Seriennummer ist die Zuordnung modellbezogen. Mehrere identische Treffer werden als unbekannt behandelt.
4. Die private IPv4-Adresse des StageWatch-Servers im Lichtnetz eingeben und **Senden** wählen. Optional **Bei der Anmeldung starten** einschalten. Das Schließen des Fensters lässt die Menüleisten-App weiterlaufen. **Stoppen** deaktiviert den Versand auch nach Neustart.
5. Unter **Produktion → Geräte** nur den Rechner bearbeiten oder als „Licht-Mac“ anlegen. Sender-IP eintragen, **grandMA3 und DMX-Key automatisch verknüpfen** aktivieren und die lokale StageWatch-IPv4 ergänzen. Speichern legt beide abhängigen Geräte an oder aktualisiert die eindeutig verknüpften Agent-Einträge. Bei anders benannten Geräten den Typ „Rechner“ unter Weitere Optionen wählen. Unabhängige Einträge ohne Bezug zum Rechner werden nicht übernommen. Ein abweichender OSC-Check am selben Kind erfordert eine manuelle Entscheidung. Deaktivieren lässt die Geräte und ihre letzten Einstellungen bestehen. Ein Adresswechsel des Rechners wird bei aktiver Verknüpfung übernommen. Ohne IP-Automatik Änderungen der Server-IP auch im Agent eintragen. Der Server lauscht in aktiven realen Produktionen für diese Prüfungen auf UDP 9031. Keine Portweiterleitung.
6. Unter **Monitoring → Licht und Timecode** beide Anzeigen prüfen. Ohne Lua entfallen Cue und Sequenz. Für die Statusprüfung sind weder OSC noch ein Plugin erforderlich.

## IP-Automatik ab 0.6

**Schon mit Agent 0.6 gekoppelt?** Die Verbindung bleibt erhalten. Der bisherige Agent kann weiterlaufen. Bei einem Update den alten Agenten außerhalb der Show regulär beenden, die App aus der DMG in Programme ersetzen und im selben Benutzerkonto starten. Die vorhandene Schlüsseldatei behalten. Auf keinem der beiden Macs „Kopplung lösen“ wählen.

### Neue Kopplung ab 0.7

1. Am Haupt-Mac als lokaler Administrator unter **Produktion → Geräte → MacBook Licht** die gespeicherte Verknüpfung öffnen. Beide aktuellen IPv4-Adressen kontrollieren. Unter **StageWatch Agent** auf **Codevergleich starten** klicken. Für höchstens zwei Minuten öffnet StageWatch TCP 9032 auf der ausgewählten lokalen Adresse für die angegebene Licht-Mac-IP.
2. Am Licht-Mac im Agenten **Stoppen** wählen, die aktuelle Lichtnetz-IP des Haupt-Macs eintragen und **IP-Automatik koppeln** wählen. Falls nötig den lokalen Netzwerkzugriff erlauben.
3. Auf beiden Macs erscheinen fünf Zeichen aus Großbuchstaben und Ziffern. Alle Zeichen vergleichen. Bei Abweichung auf beiden Macs abbrechen. Bei Übereinstimmung zuerst am Licht-Mac, dann am Haupt-Mac **Code stimmt überein** wählen. Die Codes werden nicht abgetippt. Bei Zeitüberschreitung den Vergleich erneut starten.
4. Am Licht-Mac **Senden** wählen. In einer aktiven Produktion die Anzeige **Haupt-Mac bestätigt** sowie den Empfang von grandMA3 und DMX-Key prüfen. Die drei Senderadressen wechseln zusammen. Bestätigte IP-Wechsel stehen im Ereignisprotokoll. Andere Geräte, OSC-Einträge und Netzwerkprofile bleiben unverändert.

Nur zum absichtlichen Trennen am Haupt-Mac **Kopplung lösen → Jetzt lösen** und im Agenten **Stoppen → Kopplung lösen** wählen. Für die feste Betriebsart anschließend die IP prüfen.

Beide Macs müssen im selben direkt angeschlossenen privaten IPv4-Lichtnetz liegen. UDP 9032 zum Agenten und der zugehörige Rückweg müssen erlaubt sein. Nach einer fehlenden Antwort wird im Lichtnetz über dessen gerichteten Broadcast gesucht. Das funktioniert auch bei gleichzeitigem Wechsel, wenn der Haupt-Mac seine lokale Schnittstelle wiedererkennt. Keine Suche über Router oder über andere VLANs. Bei unklarer Zuordnung, gleicher Zieladresse eines anderen Geräts, fehlender Antwort oder blockiertem Broadcast die Zuordnung vor Ort prüfen. Der Wechsel ist nicht unterbrechungsfrei.

Der kurze Vergleichscode gilt nur für die Einrichtung. Die Adressnachweise verwenden einen separaten dauerhaften Schlüssel. Die bisherigen Statusdaten auf UDP 9031 bleiben unverschlüsselt. Weiterhin ausschließlich in einem vertrauenswürdigen Techniknetz verwenden. Im Automatikbetrieb wartet der Agent vor dem ersten Versand auf die Gegenbestätigung. Nach zwölf Sekunden ohne neue Bestätigung pausiert der Versand. Der Schlüssel bleibt auf beiden Macs lokal und ist nicht Teil des Produktionsexports. Auf dem Licht-Mac liegt er geschützt im Benutzerordner unter `Library/Application Support/StageWatch Agent/pairing`.

## Show-Modus ab 0.5

Zuerst die Haupt-App aktualisieren, anschließend den Agenten außerhalb der Show ersetzen. Die vorhandene grandMA3-Agentenprüfung reicht aus. Im Agenten **Senden** aktivieren und **Automatisch** wählen. Am Haupt-Mac auf das StageWatch-Symbol in der Menüleiste klicken. **Haupt-Mac** und **Licht-Mac** zeigen den Wachschutz für Rechner und Display. „Aus“ bestätigt die Freigabe durch StageWatch. Andere Apps können den Ruhezustand weiterhin verhindern. Bei fehlender oder abgelaufener Agentenmeldung erscheint „Unbekannt“. „Gemischt“ steht für unterschiedliche bestätigte Zustände mehrerer Licht-Macs. Die Einstellungen liegen unter **Einstellungen → Allgemein → Show-Modus**. Der Licht-Mac meldet seinen Schutz auch unter **Monitoring → Systemperformance**. Frühere Agenten bestätigen keinen Wachschutz.

Im Automatikmodus bleiben Mac und Display bei Einlass, Show, Pause und Showende wach. Erst nach dem Auslass auf Abbau schalten. Auch ein Wechsel zurück zu Aufbau oder Systemcheck gibt den Schutz frei. Maßgeblich ist die Basisphase. Eine aktive reale Produktion mit Wachbedarf genügt. Beim Licht-Mac zählen nur passende aktive grandMA3-Agentenprüfungen außerhalb der Wartung. Die jeweils ausgewählte Bildschirmansicht ändert daran nichts.

**Immer wach** und **Aus** übersteuern die Automatik lokal und bleiben gespeichert. Nach einem Verbindungsverlust hält die laufende App den zuletzt bestätigten Zustand. Ist noch keine Antwort eingetroffen oder fällt die Verbindung vor Einlass aus, vor Ort **Immer wach** wählen. Nach Verbindungsrückkehr den Status prüfen. Stoppen des Versands im Automatikmodus oder Beenden des Agenten gibt dessen Schutz frei. Bei einem Neustart braucht die Automatik eine neue Bestätigung. Bei ausbleibender Antwort nach Abbau gegebenenfalls manuell ausschalten.

Die Sperren verhindern automatischen Leerlauf-Ruhezustand und automatisches Abschalten des Displays. Keine Änderung der Energieeinstellungen. MacBook geöffnet lassen, Netzteil anschließen und nicht manuell in den Ruhezustand versetzen. Bildschirmsperre, Stromausfall und App-Abstürze werden dadurch nicht verhindert.

## Mac-Vergleich ab 0.4

Zuerst StageWatch auf dem Haupt-Mac aktualisieren. Dann außerhalb der Show den bisherigen Agenten auf dem Licht-Mac im Menü beenden, die App aus der DMG in Programme ersetzen und neu starten. App-Auswahl, Zieladresse, Senden und Anmeldeobjekt kontrollieren. Die bestehende Verknüpfung bleibt gültig.

Unter **Monitoring → Systemperformance** stehen Haupt-Mac und Licht-Mac nebeneinander. Prozessor, logische Kerne, CPU, RAM, verfügbarer Speicher, Speicherdruck und Swap kommen mit dem bestehenden Lebenszeichen. Der Agent liest zusätzlich die CPU-Zeit und den residenten Speicher des eindeutig gewählten App-Prozesses. Keine Prozessliste, PID oder USB-Kennung wird übertragen. CPU-Werte benötigen zwei Messungen. Angaben zur App können bei fehlenden Leserechten entfallen. Die Messung läuft auch bei ausgeschaltetem MA System Monitor, solange Senden aktiv ist.

Der Agent liest die Zähler erst beim ohnehin fälligen Versand. Laständerungen beeinflussen das Intervall nicht. Ein alter Agent liefert weiterhin den bisherigen Status. Bei ausbleibendem Signal verschwinden die Systemwerte nach Ablauf der Empfangsfrist bei der nächsten Aktualisierung. Der Server behält nur die letzte Meldung im Arbeitsspeicher.

## MA System Monitor

Der Schalter **MA System Monitor** ist in 0.3 standardmäßig aktiv. Beim Senden mit laufender Anwendung liest der Agent über das signaturgeprüfte grandMA3 Terminal 2.5.1.1 in Programme lokal mit `sysmon 127.0.0.1`. Kein Lua, keine Steuerbefehle. SWA2 ergänzt Prozess, USB und Intervall um gefilterte Ereignisse im JSON-Format. Sitzungsnamen können Rechnernamen enthalten. Rohprotokolle werden nicht übertragen.

Mit 0.1 oder 0.2 lässt sich im grandMA3-Gerät unter **System Monitor für ältere Agenten** das Mitlesen vom Haupt-Mac einschalten. Dazu muss dort dasselbe Terminal installiert sein. Die Desktop-App beendet diesen Leser beim Wechsel auf SWA2, auch wenn am neuen Agenten die Auswertung deaktiviert ist. Die Freigabe wird nicht exportiert.

Unter **Monitoring → Licht und Timecode** stehen Quelle und letzte protokollierte Ereignisse mit MA-Uhrzeit. Der Monitor kann beim Start ältere Daten liefern. Anmeldung, Show-Ladevorgang, Parameterzahl, DMX-Key, Timecode-Sprünge und Fehlerhinweise beziehen sich auf das gelesene Protokoll. Die Sprungzahl zählt die eingelesenen Meldungen. Es gibt keinen gesicherten Nachweis für aktuelle Sessionrolle, Showdateiname, laufenden Timecode oder aktuelle Parameterfreigabe. Fehlende Einträge bleiben offen.

## Grenzen und Abnahme

Nur in einem vertrauenswürdigen, isolierten Techniknetz einsetzen. Die Statusmeldungen auf UDP 9031 sind unauthentifiziert und unverschlüsselt. Die Quell-IP dient als Filter und kann gefälscht werden. Der Agent akzeptiert nur den Wachbedarf vom konfigurierten StageWatch-Server mit passender Anfragekennung. Es gibt keine Steuerbefehle für Veranstaltungstechnik. Keine USB-Kommandos. App-Auswahl und USB-Kennung einschließlich verfügbarer Seriennummer bleiben in den lokalen Benutzereinstellungen. Der Agent liest NSWorkspace und die IOKit-Registry. Er meldet weder die Reaktionsfähigkeit der Software noch Lizenz, Parameterfreigabe, DMX-Ausgabe oder Signalqualität.

Der Agent prüft alle zwei Sekunden lokal. Beim Start und bei Änderungen sendet er den aktuellen Stand und wiederholt ihn bei längeren Intervallen einmal nach rund zwei Sekunden. Ohne Änderungen folgt ein Lebenszeichen nach 30 Sekunden (Standard), wahlweise 60 oder 2 Sekunden. Ein vollständiger Ausfall des Agenten wird nach 37, 67 bzw. 9 Sekunden ohne gültiges Paket bei der nächsten Auswertung als unbekannt angezeigt. Bei UDP-Verlust kann eine Änderung bis zum nächsten Lebenszeichen fehlen. Zuerst StageWatch aktualisieren. SWA2 erfordert den neuen Empfänger.

Altformat `SWA1:1:0` für zwei Sekunden, sonst mit Suffix `:30` oder `:60`. Zuerst Anwendung, dann USB. 1 = vorhanden, 0 = fehlt, ? = unbekannt. Keine Empfangsbestätigung. Keine Aussage zu MA-Net-Session oder Showdatei.

Vor der Show auf einem Testsystem beide Ausfälle getrennt prüfen, Versand stoppen und Wiederanlauf, Autostart, Firewall sowie Hintergrundbetrieb über die geplante Showdauer testen. Vor einem Update den alten Agenten regulär beenden und Anmeldeobjekt erneut prüfen.

## Build

Auf macOS mit Xcode Command Line Tools und der Python-Projektumgebung `bash macos/agent/build.sh` ausführen. Erstellt unter `dist/agent.*/` die DMG und prüft das Protokoll einschließlich eines Loopback-Durchlaufs von Swift zu Python. Testsender mit Loopback-Freigabe sind nicht im Paket.

## MA-Net3 auf dem Haupt-Mac

Unter Produktion → Geräte am grandMA3-Agentengerät **MA-Net3 · Standardgruppen** aktivieren. Die Anzeige unter Monitoring → Licht und Timecode setzt einen aktuellen Agenten mit laufendem grandMA3 voraus. Die lokale IPv4 und die Senderadresse stammen aus der Agentenverknüpfung. Die Freigabe ist lokal und wird nicht exportiert.

Der Server abonniert je aktiver Empfangsadresse einmal UDP 30020 für 236.4.1.0 (Administration) und 236.4.1.1 (Sessionverkehr, Standardbasis und Index 0). IGMP ist erforderlich. Keine Protokollanfragen, kein Sessionbeitritt, kein Lua, kein DMX-Abonnement. Der Empfang verursacht zusätzlichen Multicast-Verkehr am Anschluss. Viermal pro Sekunde liest der Server die Puffer begrenzt aus. Er hält nur die letzte Stationsinformation und die Empfangszeiten im Arbeitsspeicher. Keine Aufzeichnung von Sessioninhalten.

Das Paketlayout der 268-Byte-Stationsmeldung wurde mit onPC 2.5.1.1 beobachtet. Andere Versionen oder Gruppen sind nicht verifiziert. Die Zuordnung prüft Sender und eingebettete IP, ist aber nicht authentifiziert. Nur in vertrauenswürdigen Techniknetzen verwenden. Ein neuer Showname ersetzt den bisherigen. Nach fünf Sekunden ohne gültige Stationsmeldung wird der Name ausgeblendet. Nach drei Sekunden ohne zuvor empfangenen Sessionverkehr entsteht eine Signalwarnung bei der nächsten Auswertung. Fehlende Erstbeobachtungen bleiben unbekannt. Die Warnung betrifft den Empfang am Haupt-Mac. Weder Rolle noch DMX-Ausgabe sind daraus ableitbar.

[MA-Net3-Protokollübersicht](https://help.malighting.com/grandMA3/2.5/HTML/network_design_protocols.html)
