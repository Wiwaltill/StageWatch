# Erster Test mit der Veranstaltungstechnik

Diesen Ablauf vor der ersten Show mit der technischen Leitung und je einer Person pro Gewerk durchgehen. Die Tests finden in einem freigegebenen Probeaufbau statt. Eine Person beobachtet das Originalgerät, eine zweite dokumentiert StageWatch mit dem [Prüfblatt](HARDWARE_VALIDATION.md). Pro Schritt nur den einen vereinbarten Zustand ändern. Das jeweilige Gewerk bedient die Technik über seine vorhandenen Bedienelemente. StageWatch beobachtet.

**Abbruchkriterien** sind unter anderem Audioaussetzer, verzögerte Cues, verlorene Frames, beeinträchtigte Steuerverbindungen oder unerwartete Netzlast. In diesem Fall die betreffende Prüfung in StageWatch aussetzen, gegebenenfalls die Produktion pausieren und die unabhängigen Anzeigen der Gewerke verwenden. Ursache und Rückkehr zum Ausgangszustand dokumentieren. Kritische Tests nie während einer öffentlichen Veranstaltung durchführen.

**Prüfkopf**<br>
Datum und Ort _____________________ · Showdatei und Testproduktion _____________________<br>
Mac und StageWatch-Version _____________________ · Leitung und Gewerke _____________________

## 1. Installation auf dem Haupt-Mac

- [ ] Im [Installationsleitfaden](INSTALLATION_MACOS.md) Signierungsstatus, Systemanforderungen und Datenpfad prüfen. Vor einem Update den vorhandenen Bestand separat sichern. StageWatch aus dem Programme-Ordner starten und das Menü **SW** öffnen.
- [ ] Zuerst über die lokale Adresse am Mac das Administratorkonto einrichten. Zusätzlich je ein Anzeige- und Operatorkonto anlegen. Überprüfen, dass ein reiner Anzeigezugang keine Quittierung oder Konfigurationsänderung vornehmen kann.
- [ ] Die Demo lokal ohne Internet öffnen. Danach eine eigene Testproduktion aus **Karneval 2027 · 46 Objekte** mit eindeutigem Probenamen erstellen. Einen bereits bestehenden Produktivstand unverändert lassen. Angaben des Entwurfs mit Inventar und Netzplan abgleichen.
- [ ] Nur freigegebene Einzelziele zuordnen. Mehrdeutige Labels, Geräte-IDs oder IPs offenlassen. Keine produktive Prüfung in der Demo eintragen. Weitere reale Produktionen im Entwurf oder pausiert lassen.
- [ ] [LAN und iPad](ZUGRIFF.md) mit expliziter Mac-IP und geprüftem TLS-Zertifikat vorbereiten. Nach Neustart erneut anmelden. QR-Code am iPad öffnen, Hoch- und Querformat testen. Die lokale Anzeige soll auch ohne Internet aktualisieren.

## 2. Lokales Systemmonitoring

- [ ] Referenzwerte der Aktivitätsanzeige mit laufenden Showanwendungen vor dem Test notieren. **System** öffnen, mindestens zwei Messungen abwarten. CPU, RAM, SSD, Stromquelle, Netzwerk und verfügbare GPU-Daten vergleichen. Abweichende Definitionen aus [System](SYSTEM.md) beachten.
- [ ] Unter **Prozesse & Grenzen** die Prozessnamen aller verwendeten Programme und die Schwellwerte kontrollieren. Fehlende Sensoren und nicht erkannte Prozesse dokumentieren. Keine Überhitzung oder erschöpfte SSD provozieren.
- [ ] Für Tests von Verlauf und Alarmen die geprüfte Testproduktion erst dann aktivieren, wenn die eingerichteten Ziele autorisiert sind. Mit einer vorübergehend passend gewählten Testgrenze Verzögerung und Rückkehr prüfen. Ursprüngliche Grenze wiederherstellen.
- [ ] **Diagnose** prüfen. Anzahl der Browser, Datenbankgröße, Prüfrunden und Alarmbewertung plausibel? Einen Diagnoseexport lokal öffnen und vor jeder Weitergabe auf vertrauliche Inhalte prüfen.

## 3. Alarmtests

- [ ] In der Demo **Alarm → Lokaler Test** aufrufen. Information, Warnung, Fehler, kritischen Fehler, Mehrfachausfall und Serververlust einzeln anzeigen und jeweils beenden. Im Protokoll darf dadurch kein neuer echter Störfall entstehen.
- [ ] Standardmäßig bleibt der Ton aus. Erst nach Freigabe durch den Tonverantwortlichen einen vom Saal getrennten Monitorweg prüfen, dann im Browser **Ton freigeben** wählen. Leise testen und wieder deaktivieren. Visuelle Meldungen müssen auch ohne Ton erkennbar sein.
- [ ] Bei einer simulierten Störung im zweiten Browser die Wirkung einer Quittierung beobachten. Der technische Fehler bleibt bestehen, bis die Ursache behoben ist. Lokale Stummschaltung, erneutes Auftreten und Mehrfachalarm unterscheiden. Im Anschluss wieder zur Testproduktion wechseln.

## 4. Netzwerk und Switches

- [ ] Auf dem Haupt-Mac die richtige lokale IPv4 pro Schnittstelle festhalten. Automatisch erkannte Subnetze und Routing mit dem Netzplan vergleichen. Swissonic-Router zunächst nur auf die vereinbarte Erreichbarkeit prüfen. Einen erfolgreichen Ping ausschließlich als Netzbefund werten.
- [ ] Die zwei M4250 nach [Switch-Anleitung](SWITCHES.md) nacheinander konfigurieren. SNMP-Leseprofil, physische Portreihenfolge und zwölf ifIndex-Werte je Gerät durch die Netzwerkleitung bestätigen lassen. Pflichtports und PoE nur nach eindeutiger Zuordnung aktivieren.
- [ ] Link, Duplex, Geschwindigkeit und RX/TX getrennt mit der Managementansicht vergleichen. Kupfer, SFP und die drei Dock-Ports prüfen. Einen unkritischen Testport nur im vereinbarten Probefenster durch das Gewerk unterbrechen und wieder verbinden. Erwartete Folgegeräte mit der Topologie abgleichen.

## 5. Companion und Kameras

- [ ] HTTP-Freigabe, Port und vorhandene Labels in Companion mit [Schnittstellen](SCHNITTSTELLEN.md) abgleichen. Nur eindeutige Instanzen zuordnen. Alle vier Stream Decks anhand ihrer Surface-ID prüfen. Einen lokalen USB-Anschluss, drei Docks und die zugehörigen Decks getrennt dokumentieren.
- [ ] Beide Alpha 7 IV ausschließlich über ihre bestehenden Companion-Module beobachten. Keine zweite Kameraverbindung öffnen. Je Kamera eine kurze Testaufnahme durch das Kamerateam starten und beenden lassen. REC, Schätzung der Dauer, Akku, externe Versorgung, Kartenslot, Restzeit und Alter mit dem Display vergleichen.
- [ ] Am Hisense-TV die Eingangswahl und den tatsächlichen Bildinhalt separat kontrollieren. In der Probe Standby und fehlendes Bild auf einem Testeingang unterscheiden. Ein ausgewähltes HDMI-Signal beweist keine sichtbare Wiedergabe.

## 6. Show-Timer

- [ ] Den lokalen Port des vorhandenen Show-Timers eintragen. Die drei iPads und das Apple TV anhand ihrer wirklichen Client-IDs zuordnen. Gerätebezeichnung und Plattform gegen die Anzeige des Timers prüfen.
- [ ] Ein Test-iPad in Standby versetzen. Das Meldefenster des Show-Timers abwarten, dann wieder verbinden. Zeitpunkt, Aktualisierungsintervall und ggf. Reload-Hinweis dokumentieren. Clientstatus und sichtbaren Timerinhalt getrennt beurteilen.

## 7. ATEM

- [ ] Die Companion-Instanzen des ATEM 2 M/E Constellation HD und ATEM SDI Pro ISO nach [Recording](RECORDING.md) unterscheiden. Beim Constellation Program und Preview beider M/E mit ATEM Software Control vergleichen.
- [ ] Beim ISO vor Aufnahmebeginn den Zustand ohne Medium und anschließend mit dem vorgesehenen Testmedium prüfen. Während einer Aufnahme keine SSD trennen. Dauer, Restzeit, Volume und globale REC-Anzeige kontrollieren.
- [ ] In der Erwartungsmatrix die drei Recorder für die Testphase anfordern. Von den Gewerken je eine kurze Aufnahme bestätigen lassen. Nacheinander einen geplanten Stopp und die Wiederaufnahme beobachten. Nach dem regulären Abschluss die tatsächlich erzeugten Dateien einschließlich jedes ISO-Kanals separat öffnen und beurteilen.

## 8. NDI

- [ ] Die zwei QLab-Ausgänge und den Multiview-Ausgang den fünf Empfängern zuordnen. Jeweils IP oder vorhandene Companion-Instanz, Sollquellenname, Format, Rate und Ziel nach [Signalwege](VIDEO.md) prüfen. Keine zusätzlichen NDI-Empfänger zum Monitoring öffnen.
- [ ] Beide HDMI-Magewell, den SDI-Magewell und beide BirdDog PLAY einzeln gegen das jeweilige Endgerät prüfen. Die Schritte Konfiguration, Quellenauswahl, empfangene Daten und sichtbares Bild separat dokumentieren.
- [ ] Eine fehlende Testquelle und ein falsches Testformat am Probeaufbau beobachten. Bei laufendem Decoder ohne Signal darf die Netzantwort allein keine positive Bildbestätigung ergeben. **Bild vor Ort bestätigen** erst nach Sichtprüfung nutzen. Für dauerhaften Nachweis im Systemcheck protokollieren.

## 9. Audio

- [ ] Nach [Audio-Anleitung](AUDIO.md) einen QLXD4, anschließend alle sechs parallel zu Wireless Workbench beobachten. Kanalnummer, Frequenz und Sender gegen die Geräte prüfen. Batteriebalken und tatsächlich gemeldete Prozentwerte getrennt vergleichen.
- [ ] Einen vorgesehenen Reservesender ausgeschaltet lassen, aktiven Empfänger erkennen und Phasenregel prüfen. Batteriewarnungen mit geeignetem Testakku oder Simulation prüfen. Frequenzen, Gain und Synchronisierung unverändert lassen.
- [ ] Beim M32R Live Identität und ausgewählte Kanal- und Buswerte mit der Pultanzeige vergleichen. M32-Edit parallel beobachten. Audiowiedergabe, Mute-Wirkung und Clock-Lock durch die Audioleitung separat kontrollieren.

## 10. Licht und Timecode

- [ ] Beim [QLab-Test](SHOW.md) freigegebenen Workspace, Cue-Liste, laufende und bereitstehende Cue vergleichen. Nur die Showbedienung löst Cues aus. Bei gesperrtem Workspace den Zugriffsschutz beibehalten.
- [ ] Die vorhandene CoreMIDI-Quelle auswählen. Für ArtTimeCode die Quell-IP, freie lokale IPv4 und Stream-ID prüfen. Bei Portkonflikt die Prüfung aussetzen. Kein bestehendes Routing oder produktiven Empfänger verdrängen.
- [ ] Nur gleich laufende Quellen derselben Timeline vergleichen. Die Startbereiche 01, 10 und 11 Stunden, einen Titelwechsel, geplante Pause und Wiederkehr prüfen. **Timecode-Bedarf** für geplanten Stillstand ausschalten. Abweichungen und Messunsicherheit notieren.
- [ ] grandMA3 onPC mit dem Lichtverantwortlichen prüfen. Den optionalen [OSC-Export](grandma3/README.md) ausschließlich in einer freigegebenen Testshow und manuell einrichten. Heartbeat und Sequenz abgleichen. Session, Slot, DMX-Key, Parameterfreigabe und Lichtausgabe direkt an der Konsole kontrollieren.

## 11. Komplette Generalprobe

- [ ] Alle erwarteten Geräte kontrollieren. Jeden offenen Punkt entweder nachweisen oder mit Zuständigkeit als offen dokumentieren. Ablauf **Aufbau → Systemcheck → Einlass → Show → Pause → Show → Showende → Abbau** gemeinsam durchlaufen. Show und Pause erneut wechseln.
- [ ] Systemcheck mit echten Referenzwerten durchführen, manuelle Sichtprüfungen bestätigen und erzeugtes PDF kontrollieren. Das [Dashboard](WIDGETS.md) für den externen Monitor konfigurieren und sperren. Überprüfen, ob kritische Meldungen am Mac und iPad lesbar bleiben.
- [ ] Eine vollständige Probe zeitlich dokumentieren. Vergleich mit der Ausgangslast aus Schritt 2 durchführen. CPU, RAM, Netzlast, Prüfalter, Audioqualität, Cue-Timing und Frameverluste festhalten. Ein kurzer synthetischer [Lasttest](LASTTEST.md) ersetzt diese Probe nicht.

## 12. Ausfall und Wiederherstellung

- [ ] In einem gesonderten Testfenster Browser schließen und erneut öffnen, iPad-WLAN kurz unterbrechen und Standby prüfen. Veraltete Werte müssen kenntlich werden. Verbindungswarnung, letzte Aktualisierung und Rückkehr mit der Uhr vergleichen.
- [ ] Einen kompletten Switch-Ausfall ausschließlich in der Simulation oder einem isolierten Ersatzaufbau prüfen. Die vermutete Ursache und betroffene Folgegeräte nachvollziehen. Protokoll, Quittierung, Dauer und erneuten Alarm nach tatsächlicher Erholung kontrollieren.
- [ ] In der Testphase Show den Beenden-Dialog der Menüleiste aufrufen und abbrechen. Außerhalb der Show anschließend kontrolliert neu starten. Einmal neu anmelden und Produktionsstatus, Phase, Gerätekonfiguration und frische Messwerte prüfen.
- [ ] Eine verifizierte [Sicherung](SICHERUNG.md) anlegen und geschützt separat aufbewahren. Wiederherstellung nur mit Testdaten auf einem isolierten System proben. Konten prüfen, erneut anmelden und zurückgespielte reale Entwürfe vor einer Aktivierung einzeln kontrollieren.
- [ ] Zum Abschluss die Testproduktion pausieren. Bestätigen, dass sie keine Abfragen mehr erzeugt. Kritische Abweichungen, Ersatzverfahren, Zuständigkeiten und Nachtesttermin festhalten. Die technische Leitung entscheidet nach dokumentierter Hardwareprüfung ausdrücklich über den Einsatz.

**Abschluss**<br>
Offene Punkte und Referenz zum Protokoll ________________________________________________<br>
Rückfallverfahren und Zuständige ______________________________________________________<br>
Datum und Entscheidung der technischen Leitung __________________________________________
