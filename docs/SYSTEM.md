# Systemüberwachung auf dem Haupt-Mac

Unter **System** zeigt StageWatch alle fünf Sekunden lokale Messungen vom Rechner, auf dem der Server läuft. Diese Daten sind auch in einer Demo als echte lokale Serverdaten gekennzeichnet. Nur aktive reale Produktionen erhalten einen Messverlauf und Alarmmeldungen. In einer aktiven realen Produktion mit verknüpfter grandMA3-Agentenprüfung zeigt **Monitoring → Systemperformance** zusätzlich den [Licht-Mac](LIGHT_AGENT.md). Die Vergleichskarten wechseln bei wenig Platz untereinander. CPU-Werte sind Mittelwerte seit der vorigen Messung des jeweiligen Macs. Die Intervalle können unterschiedlich sein. Die App-CPU bezieht sich auf einen Kern und kann über 100 % liegen. Verläufe und Grenzwerte gelten weiterhin für den Haupt-Mac. RAM und Swap werden in GiB dargestellt.

**Prozesse & Grenzen** öffnet die Konfiguration je Produktion. Die Auswahlliste mit laufenden Apps steht nur am lokalen Browser zur Verfügung. Ein exakter Prozessname kann auch von Hand eingetragen werden. Die vordefinierten Namen anhand der installierten Apps kontrollieren. Zur Prozessgruppe zählen passende Hauptprozesse und deren Kinder. Ein beendeter Prozess wird erst nach zuvor beobachtetem Lauf als beendet gemeldet. Ein Wechsel des ältesten Startzeitpunkts erhöht den Neustartzähler. Die Anwendung wird niemals neu gestartet. Ob ein Prozess korrekt reagiert, muss über seine eigene Schnittstelle oder manuell geprüft werden. Der Arbeitsspeicher entspricht der Summe residenter Speicheranteile, inklusive potenziell mehrfach gezählter gemeinsamer Seiten. Die Gruppenauslastung kann über 100 % liegen.

Warnung und Fehler lassen sich durch Leeren des jeweiligen Feldes abschalten. Die Verzögerung gilt in beiden Richtungen. Die Hysterese erweitert die bestehende Stufe in Richtung Normalbetrieb. Bei fehlender Messung gibt es keine positive Entwarnung. Die angezeigte Grenzwertüberschreitung wird als Systemereignis mit dem Gerätenamen „Mac · …“ protokolliert. Netzteilverlust erfordert zuvor beobachtete Netzversorgung.

| Messung | Quelle und Grenzen |
| --- | --- |
| CPU, RAM, Swap | [psutil](https://psutil.readthedocs.io/) liest Betriebssystemzähler. CPU-Auslastung benötigt zwei gültige Messungen. RAM-Verbrauch ist Gesamtmenge minus verfügbarer Speicher. |
| SSD und Volumes | Freier Speicher auf dem Startvolume, weitere lokale Volumes unter /Volumes und systemweiter Lese- und Schreibdurchsatz. |
| Netz | Je Schnittstelle getrennte RX- und TX-Differenzen. macOS nutzt die vollständigen lokalen Bytezähler von netstat -ibn. Beim Wechsel zur Ersatzquelle psutil beginnt die Differenzbildung neu. Prozent nur bei positiver Linkrate. Ein Zählerrücksprung oder eine Pause über 15 Sekunden verwirft die Rate. WLAN-Linkraten sind keine garantierten Nettoraten. |
| GPU | Optionaler IORegistry-Zähler Device Utilization % bei genau einem gültigen Wert im Bereich 0 bis 100. Kein garantierter API-Vertrag, keine Schätzung. |
| Thermik, Druck, Strom | [NSProcessInfo.thermalState](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.enum), optionales sysctl für die Speicherdruckklasse und Kerntypen, psutil und pmset für Batterie und Ladestatus. Ohne lesbare Quelle bleibt das Feld offen. |
| Verlauf | Nach Serverstart wächst das Zeitfenster im Dashboard standardmäßig auf fünf Minuten und zeigt dann fortlaufend die letzten fünf Minuten. Auf dem Mac sind andere Zeiträume unter Darstellung → Dashboard-Diagramme wählbar. Systemperformance hat eine eigene Zeitwahl. Je Produktion maximal 720 Rohmessungen und 8640 verdichtete Fünf-Minuten-Maxima im Arbeitsspeicher. Höchstens 360 Punkte je Diagramm. Spitzen und Verlauf gelten seit Start dieses Servers und werden beim Beenden verworfen. |

Schnittstellen sind GET /api/system/{pid}?minutes=5, GET /api/system/apps und POST /api/system/{pid} für die Einstellungen. Die Prozessliste enthält ausschließlich Namen. Kein Prozess wird gesteuert. Die Messung benötigt weder Root noch einen externen Dienst. Die ersten beiden Abtastungen auf einem Apple-Silicon-Mac unter macOS 15.7.7 lieferten 12 Performance- und 4 Effizienzkerne, 27 Interfaces, GPU-Zähler, Stromversorgung, Temperaturklasse und Speicherdruck. Eine belastbare Gegenprüfung bei thermischer Last, unter Akkubetrieb und beim Hotplug von Interfaces und Datenträgern steht aus.

Die App **Multiview** läuft als Prozess **NDIMultiview**. Frühere App-Namen wie „NDI-Multiview“ bleiben kompatibel. „Läuft“ bestätigt den Prozess. NDI-Ankündigung und Bildfortschritt werden getrennt ausgewertet.

## LACP am Haupt-Mac

Bei aktiver realer Produktion liest StageWatch auf macOS einmal pro Sekunde lokal den ersten Verbund `bond0`. Die Prüfung erwartet mindestens zwei Leitungen. Sie zählt nur ausgewählte Mitglieder, bei denen Mac und Gegenstelle Synchronisation, Empfang und Versand melden. Der physische Link allein genügt nicht. Weitere Verbünde werden nicht überwacht.

- **Warnung „Redundanz verloren“** bei nur einer von zwei aktiven Leitungen. Der Name der inaktiven Schnittstelle erscheint, wenn macOS sie noch aufführt. Kabel, Adapter und LAG-Zuordnung am Switch prüfen.
- **Kritisch** bei keiner aktiven Leitung oder verschwundenem erkanntem Verbund.
- **Status nicht lesbar** bei fehlender Auskunft. Ein bestehender kritischer Alarm bleibt dann offen.

Die Meldung erscheint im Alarmbereich und im Menüleistenfenster. Der Ton folgt Phase, lokalen Einstellungen, Quittierung und Stummschaltung. Bei Rückkehr schließt der Vorfall automatisch. Auf einem Mac ohne erkannten Verbund entsteht keine Meldung. Die Prüfung beginnt mit dem lokalen Server. Erkennungszeit und Anzeige hängen zusätzlich von macOS, LACP-Aushandlung und der Aktualisierung der Oberfläche ab. Keine Prüfung von VLAN-Verkehr, NDI oder Art-Net.

## Wechsel der lokalen IPv4-Adresse

Der macOS-Server prüft beim Start und anschließend etwa jede Sekunde die lokalen Schnittstellen. Nur aktive reale Produktionen nehmen teil. Die erste Zuordnung erfordert eine eindeutig passende, aktive Adresse. Der Server merkt sie sich je Feld in den lokalen Produktionseinstellungen. Eine erfolgreiche Änderung steht als Information mit alter und neuer Adresse im Ereignisprotokoll.

- Physische Anschlüsse werden anhand eines Fingerabdrucks ihrer MAC-Adresse erkannt. Ein LAG wird über seinen Namen, ein VLAN über den übergeordneten Anschluss und seine VLAN-ID unterschieden. Damit können mehrere VLANs dieselbe MAC-Adresse verwenden.
- StageWatch aktualisiert lokale Companion-Adressen, lokale Netzreferenzen, Empfangsadressen und erkannte lokale Anwendungs- und Timecode-Adressen. Ein gerichteter ArtTimeCode-Broadcast folgt der Broadcast-Adresse des Netzes. Der Prüfplan wird neu eingelesen und betroffene Empfänger werden neu zugeordnet.
- Ohne aktive Verbindung, bei mehreren IPv4-Adressen desselben Anschlusses, mehrdeutiger Zuordnung oder weiterhin lokal belegter alter IP bleibt das Feld unverändert. Eine abweichende manuelle Eingabe ersetzt die bisherige Bindung. Bei wechselnder privater WLAN-MAC oder neuem Adapter die Adresse einmal kontrollieren und gegebenenfalls neu eintragen.
- Die Bindungen werden nicht mit der Produktion exportiert. Der Export enthält weiterhin die konfigurierten Adressen und bei gewählter Historie auch die Adresswechsel. Frühere Berichte bleiben unverändert.

Der Abgleich ändert weder macOS noch den LAN-Zugang des Servers, Zertifikate, Zugangsdaten oder externe Programme. Bei gewechselter Companion-Adresse den lokalen Lesezugang für den neuen Ursprung prüfen. Ein fest eingetragenes Sendeziel am Licht-Mac muss ohne [IP-Automatik](LIGHT_AGENT.md#ip-automatik-ab-06) separat angepasst werden.
