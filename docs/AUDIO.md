# Audio und Funk

## Schallpegel Schorsch

Auf dem StageWatch-Mac unter Geräte „Schallpegel Schorsch“ mit Gewerk Audio anlegen. Die Prüfung „Mac-Prozess“ erkennt die lokale Anwendung. Unter **Monitoring → Audio und Funk** stehen App-Status und letzter gespeicherter Messpunkt. Die Aufzeichnung in Schorsch selbst starten und beenden. Im Aufbau und Abbau ist die Prüfung standardmäßig optional. In der Show werden zusätzlich zur App aktuelle Messpunkte erwartet. Eigene Phasenregeln haben Vorrang.

StageWatch liest bei laufender App ausschließlich die lokale Datei `~/Library/Application Support/Schallpegel Schorsch/paul-daten.json` (Format v1, maximal 16 MiB). Schorsch bündelt die Messung in Zehnsekundenblöcken und speichert typischerweise nach 30 bis 40 Sekunden. Ein offenes Protokoll mit einem höchstens 75 Sekunden alten Messpunkt gilt als aktuell. Der Zeitstempel entsteht aus Messbeginn und Sekundenoffset. Bei mehreren offenen Protokollen zählt der jüngste gültige Punkt. Der Zeitpunkt einer Dateiänderung allein reicht nicht aus.

Fehlt die Datei, ist sie unlesbar oder sind noch keine gültigen Punkte vorhanden, bleibt der Nachweis offen. Die Prüfung bewertet weder Kalibrierung, Schallpegelgrenzen noch den Zustand des Mikrofons. Keine Aufnahme, kein Zugriff auf den Audioeingang, keine Cloud-Abfrage und keine Übernahme von Projektnamen oder Messreihen in StageWatch.


## Funkübersicht einrichten

1. Im Geräteeditor die sechs Empfänger aus der Karneval-Vorlage öffnen oder einzeln anlegen. Jeweils die tatsächliche Geräte-IPv4, einen frei wählbaren Anzeigenamen, „Shure QLXD4“ und die Funkkanalnummer für die Übersicht eintragen. Die Nummer ändert weder die Frequenz noch die Geräte-ID. Doppelte Nummern erscheinen als Hinweis.
2. Unter „Erwartungen“ je Phase für die regulären Empfänger die Kommunikation fordern. Für Reserven „Optional“ wählen. Ein fehlender Sender löst allein keinen Empfängerausfall aus. Eine explizite Mindestanforderung an die Batterie ist bei ausgeschaltetem Sender nicht überprüfbar. Diese Anforderung nur in Phasen mit erwarteter Sendernutzung setzen.
3. In der Funkübersicht Geräte-ID, Kanalname, Sender, Frequenz und Batteriewerte gegen die Empfängeranzeige prüfen. Die Uhrzeit bezeichnet die letzte Prüfung, auch bei erfolglosem Abruf. Über die Meldungen lässt sich die Ursache im Protokoll nachverfolgen.

Die [Shure Command Strings für QLX-D](https://content-files.shure.com/Pubs/qlx-d_digital_wireless/qlx-d-network-string-commands.pdf#page=1) bestätigen TCP 2202. Die Verbindung wird in jeder regulären Prüfrunde einmal pro Empfängeradresse und Port neu geöffnet und anschließend geschlossen. Zwischen GET-Anfragen liegen mindestens 50 ms. Pro Abruf höchstens zehn GETs in 2,1 Sekunden. Die nächste Runde verbindet sich nach einem Abbruch neu. Kein SET, keine Synchronisierung, keine Änderungen von Gain, Frequenz oder Metering.

- Die Auswertung trennt Empfängerantwort und gemeldeten Sendertyp. Ein unbekannter Sender kann ausgeschaltet, nicht erreichbar oder nicht auswertbar sein. Der Sendertyp belegt keine störungsfreie Funkverbindung.
- Die Werte `battery_bars` sind die gemeldeten 0–5 Balken. Für Akkus mit gemeldetem Typ LION werden nur gültige, explizit gemeldete `battery_percent` (0–100) und `battery_minutes` ausgewiesen. Bereichsfehler und dokumentierte Fehlercodes bleiben unbekannt. Siehe [Batteriestatus und Sendertyp](https://content-files.shure.com/Pubs/qlx-d_digital_wireless/qlx-d-network-string-commands.pdf#page=3).
- Mute wird nur bei ULXD6/8 abgefragt. Für QLXD1/2 bleibt das Feld offen. Verschlüsselungswarnungen werden ausgewiesen. Für RF und Audio verarbeitet StageWatch nur bereits während der Abfrage eintreffende SAMPLE-Nachrichten. Das erforderliche Einschalten des Meterings wäre ein Schreibzugriff. Deshalb sind leere Felder zu erwarten. Die Rohwerte reichen von 0 bis 115 für RF und 0 bis 50 für Audio. AX steht für Antenne A, XB für B, XX für keine von beiden. Siehe [Metering und Fehlerwerte](https://content-files.shure.com/Pubs/qlx-d_digital_wireless/qlx-d-network-string-commands.pdf#page=5).

## Midas M32R Live

Am Geräteobjekt „Midas M32R“ wählen. Adresse und optional bis zu acht Eingänge (1–32) sowie acht Busse (1–16) als kommagetrennte Nummern eintragen. Ohne Kanalauswahl entfallen die Abfragen für die Kanal- und Busnamen und Mutes.

Die Implementierung orientiert sich am **inoffiziellen** [X32/M32 OSC Remote Protocol, Patrick-Gilles Maillot](https://x32ram.com/wp-content/uploads/download-files/X32-OSC.pdf#page=11). Nach der Identifikation per `/xinfo` werden nur für das Modell M32R einzelne OSC-Adressen **ohne Argumente** an die konfigurierte Unicast-Adresse abgefragt. Pro Abruf maximal 37 Nachrichten im Abstand von mindestens 20 ms, insgesamt höchstens 2,1 s. Kein XRemote, kein Showdump, kein Metering oder sonstiges Abonnement.

Die Anzeige umfasst Pultname, Modell, Firmware, Show, [markierten Menüeintrag](https://x32ram.com/wp-content/uploads/download-files/X32-OSC.pdf#page=46), [Clock-Einstellung](https://x32ram.com/wp-content/uploads/download-files/X32-OSC.pdf#page=58) und gegebenenfalls Namen und Mix-Schalter der gewählten Kanäle und Busse. Der Slot kann eine Cue, Szene oder ein Snippet bezeichnen. Eine geladene Szene, effektive Stummschaltung unter Berücksichtigung von DCA-Gruppen, Audiopegel und Clock-Lock lassen sich so nicht bestätigen. Unbeantwortete Einzelwerte bleiben offen.

## Abnahme vor dem Einsatz

| Gerät und Modell | Protokoll, Port und Einrichtung | Messwerte | Automatisch geprüft | Hardwareprüfung, Grenzen und mögliche Nebenwirkungen |
|---|---|---|---|---|
| 6 × Shure QLXD4 | TCP 2202, je eine IP, Nummer und Prüfung | Identität, Kanal, Frequenz, Sender, Batteriefelder, Verschlüsselung, ggf. Mute und SAMPLE | Sechs simulierte Gegenstellen, Verbindungsfehler und Wiederaufnahme, ausgeschalteter Sender, Fehlercodes, reine GET-Abfragen | Erst einen Empfänger, dann alle sechs parallel zu Wireless Workbench testen. Zeitweise belegte TCP-Verbindungen und Verbindungsgrenzen beobachten. AA und Shure-Akku prüfen, Reservephasen und Ausfallwiederkehr protokollieren. Kein eigenes Metering. |
| Midas M32R Live | OSC über UDP 10023, IPv4, optionale Kanal- und Buslisten | Identität, Show, Slot, Clock-Konfiguration, Mix-Schalter | Simulierter M32R und Fremdmodell, gültige und ungültige Auswahlen, ausschließlich parameterlose Queries | Modellkennung und Antwortformate mit der installierten Firmware vergleichen. M32-Edit parallel prüfen. Zusätzliche UDP-Last und Antwortverluste beobachten. Keine Bestätigung der aktiven Szene oder des Clock-Lock. |

Für beide Geräteklassen steht die Hardwareabnahme aus. Bei Beeinträchtigung einer Steueranwendung die jeweilige Prüfung deaktivieren.

## Sennheiser SR IEM G4

Unter Geräte den Modellnamen und die IPv4-Adresse des stationären Senders angeben. Die Prüfung erscheint unter Audio und Funk. Grün steht für gültige Senderdaten bei freigegebenem HF-Ausgang. HF-Mute ergibt eine Warnung. Damit sind weder ein tatsächlicher HF-Empfang am Taschenempfänger noch dessen Akku oder Audiopegel bestätigt.

Der Adapter nutzt ausschließlich parameterlose GET-Anfragen gemäß [Sennheiser TI 1254](https://www.sennheiser.com/globalassets/digizuite/41944-en-ti_1254_metromediensteuerung_ewg4_en.pdf) mit CR-Abschluss für Mode, Frequency, Mute, Name und FirmwareRevision. Keine Push-Anmeldung, keine Steuerbefehle. UDP 53212 muss lokal frei sein. Bei belegtem Port bleibt der Zustand unbekannt. Die Sender werden nacheinander abgefragt.
