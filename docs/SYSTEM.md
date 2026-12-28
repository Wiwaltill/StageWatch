# Systemüberwachung auf dem Haupt-Mac

Unter **System** zeigt StageWatch alle fünf Sekunden lokale Messungen vom Rechner, auf dem der Server läuft. Diese Daten sind auch in einer Demo als echte lokale Serverdaten gekennzeichnet. Nur aktive reale Produktionen erhalten einen Messverlauf und Alarmmeldungen. Andere Macs liefern in dieser Version keine Daten. Ein weiterer Collector kann später denselben Ergebnisvertrag verwenden.

**Prozesse & Grenzen** öffnet die Konfiguration je Produktion. Die Auswahlliste mit laufenden Apps steht nur am lokalen Browser zur Verfügung. Ein exakter Prozessname kann auch von Hand eingetragen werden. Die vordefinierten Namen anhand der installierten Apps kontrollieren. Zur Prozessgruppe zählen passende Hauptprozesse und deren Kinder. Ein beendeter Prozess wird erst nach zuvor beobachtetem Lauf als beendet gemeldet. Ein Wechsel des ältesten Startzeitpunkts erhöht den Neustartzähler. Die Anwendung wird niemals neu gestartet. Ob ein Prozess korrekt reagiert, muss über seine eigene Schnittstelle oder manuell geprüft werden. Der Arbeitsspeicher entspricht der Summe residenter Speicheranteile, inklusive potenziell mehrfach gezählter gemeinsamer Seiten. Die Gruppenauslastung kann über 100 % liegen.

Warnung und Fehler lassen sich durch Leeren des jeweiligen Feldes abschalten. Die Verzögerung gilt in beiden Richtungen. Die Hysterese erweitert die bestehende Stufe in Richtung Normalbetrieb. Bei fehlender Messung gibt es keine positive Entwarnung. Die angezeigte Grenzwertüberschreitung wird als Systemereignis mit dem Gerätenamen „Mac · …“ protokolliert. Netzteilverlust erfordert zuvor beobachtete Netzversorgung.

| Messung | Quelle und Grenzen |
| --- | --- |
| CPU, RAM, Swap | [psutil](https://psutil.readthedocs.io/) liest Betriebssystemzähler. CPU-Auslastung benötigt zwei gültige Messungen. RAM-Verbrauch ist Gesamtmenge minus verfügbarer Speicher. |
| SSD und Volumes | Freier Speicher auf dem Startvolume, weitere lokale Volumes unter /Volumes und systemweiter Lese- und Schreibdurchsatz. |
| Netz | Je Schnittstelle getrennte RX- und TX-Differenzen. Prozent nur bei positiver Linkrate. Ein Zählerrücksprung oder eine Pause über 15 Sekunden verwirft die Rate. WLAN-Linkraten sind keine garantierten Nettoraten. |
| GPU | Optionaler IORegistry-Zähler Device Utilization % bei genau einem gültigen Wert im Bereich 0 bis 100. Kein garantierter API-Vertrag, keine Schätzung. |
| Thermik, Druck, Strom | [NSProcessInfo.thermalState](https://developer.apple.com/documentation/foundation/processinfo/thermalstate-swift.enum), optionales sysctl für die Speicherdruckklasse und Kerntypen, psutil und pmset für Batterie und Ladestatus. Ohne lesbare Quelle bleibt das Feld offen. |
| Verlauf | Je Produktion maximal 720 Rohmessungen und 8640 verdichtete Fünf-Minuten-Maxima im Arbeitsspeicher. Höchstens 360 Punkte je Diagramm. Spitzen und Verlauf gelten seit Start dieses Servers und werden beim Beenden verworfen. |

Schnittstellen sind GET /api/system/{pid}?minutes=5, GET /api/system/apps und POST /api/system/{pid} für die Einstellungen. Die Prozessliste enthält ausschließlich Namen. Kein Prozess wird gesteuert. Die Messung benötigt weder Root noch einen externen Dienst. Die ersten beiden Abtastungen auf einem Apple-Silicon-Mac unter macOS 15.7.7 lieferten 12 Performance- und 4 Effizienzkerne, 27 Interfaces, GPU-Zähler, Stromversorgung, Temperaturklasse und Speicherdruck. Eine belastbare Gegenprüfung bei thermischer Last, unter Akkubetrieb und beim Hotplug von Interfaces und Datenträgern steht aus.

Die App **Multiview** läuft als Prozess **NDIMultiview**. Frühere App-Namen wie „NDI-Multiview“ bleiben kompatibel. „Läuft“ bestätigt den Prozess. NDI-Ankündigung und Bildfortschritt werden getrennt ausgewertet.
