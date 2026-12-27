# StageWatch im Showbetrieb

## Vor dem ersten Einsatz

Oben die Produktion wählen. Der Browser merkt sich die Auswahl lokal. Der Server prüft alle Produktionen weiter. Nur eine ausdrücklich als Demo markierte Produktion simuliert Befunde. Für einen neuen Aufbau die Startphase mit ★ markieren und über „Zur Startphase“ auswählen. Die Auswahl der Startphase allein wechselt den laufenden Betrieb nicht.

Die technische Anzeige zeigt den letzten Gerätebefund. Darunter steht die Bewertung für die aktive Phase. Grau oder „Nicht konfiguriert“ bedeutet fehlende Evidenz. „Keine Prüfung eingerichtet“ bedeutet, dass für das Objekt aktuell kein Adapter ausgewählt ist. ATEM-Aufnahme, grandMA3-Showfile, QLXD-Funkzustand, QLab-Wiedergabe und tatsächliche NDI-Bilder müssen ohne geeignete Telemetrie manuell geprüft werden. Der Companion-Modulstatus allein bestätigt diese Funktionen nicht.

## Phasen wechseln

Im festen Phasenstreifen stehen Symbol, Name, Dauer und Startzeit. Pfeile wählen benachbarte Phasen in der gespeicherten Reihenfolge. Das Menü öffnet jede Zielphase direkt. Die Vorschau zeigt neue Anforderungen und vorhandene Probleme. Details aufklappen, Ziel prüfen und ausdrücklich bestätigen. Schließen verwirft den Wechsel. Der Wechsel löst keine Gerätesteuerung aus. Nach einem Neustart bleibt die aktive Phase erhalten.

Unter **Phasen** lassen sich Name, Symbol, Farbe, Beschreibung, Standardverhalten, Alarmstufe, Übergang sowie Auslöse- und Erholungszeit ändern. Die Reihenfolge mit den Pfeilen anpassen. Änderungen vor dem Verlassen speichern. Vor dem Löschen einer aktiven oder als Start markierten Phase eine andere auswählen. Verwaiste Prüfpunkte neu zuordnen oder entfernen.

| Phase | Vorgabe |
| --- | --- |
| Aufbau | Technische Probleme informativ protokollieren |
| Systemcheck | Verfügbare Verbindungen und Betriebsbereitschaft prüfen |
| Einlass | Aufnahmebereitschaft, Betrieb und Eingang prüfen |
| Show | Aufzeichnung und verfügbare Signalnachweise fordern |
| Pause | Infrastruktur und Aufzeichnung weiter überwachen, QLXD standardmäßig optional |
| Showende | Laufende Aufnahmen und Abschlusskontrolle beachten |
| Abbau | Technische Befunde als Information erhalten |

**Timecode-Bedarf** schaltet die bedingte Anforderung für die Produktion ein oder aus. Sie setzt einen gemappten booleschen Messwert running voraus. Ein eigener MIDI- oder Art-Net-Empfänger ist nicht enthalten.

## Erwartungen

Über **Erwartungen** die Matrix öffnen. Spalten sind Phasen. Zeilen nach Gewerk oder Standort gruppieren und über Suche oder Gruppenfilter eingrenzen. Einzelne Zeilen oder alle sichtbaren Zeilen auswählen. Eine Zelle der Auswahl öffnen. Im Panel zwischen Objekten, Gewerk, Phase und allgemeinen Regeln wählen. Für die Vorabprüfung die entsprechende Option markieren.

Pro Ebene ersetzt eine eigene Liste den geerbten Satz. Objektregeln haben Vorrang vor Gewerks-, Phasen- und allgemeinen Regeln. Fehlt auf einer Ebene eine Vorabregel, gilt dort die Betriebsregel. Ohne eigene Regeln gelten die integrierten Voreinstellungen. Gruppenregeln gelten für Geräte mit dem gesamten benötigten Funktionsumfang. Der Editor leitet die möglichen Regeln vom angeklickten Objekt ab. Bei Mehrfachauswahl stehen gemeinsame Fähigkeiten zur Verfügung. ★ kennzeichnet Objektregeln. „Keine Vorgabe“ setzt die Liste bewusst leer. „Zurücksetzen“ entfernt die Überschreibung.

Über „Kopieren“ oder „Liste kopieren“ eine Regel oder Liste zwischenspeichern, das Panel schließen, Ziel öffnen und einfügen. Beim Kopieren einer Phase bleiben Ziel-ID und Name erhalten. Mit der Zuordnung signal, source oder running im generischen Companion-Modul nur tatsächlich vorhandene Variablen verwenden. Keine numerischen Grenzwerte für Textvariablen setzen.

## Alarmierung

Das Dashboard zeigt unerfüllte Erwartungen und kritische Blocker unmittelbar. Meldungen folgen nach Ablauf der Übergangs- und Auslösezeit. Die Erholungszeit verhindert ein sofortiges Schließen bei kurzen Unterbrechungen. Eine Störung pro Objekt bündelt gleichzeitige Abweichungen. Bei vorgelagerten Störungen zeigt StageWatch den Zusammenhang. Ein technischer Fehler kann während des Aufbaus rein informativ sein.

Im Störungsprotokoll den Haken für die Quittierung verwenden. „Stumm“ unterdrückt die Meldung für 1 bis 1440 Minuten, 0 hebt die Unterdrückung auf. Beides gilt für die aktuelle Meldung. Beim Phasenwechsel werden offene Meldungen mit Vermerk beendet und für die Zielphase neu bewertet. Das Protokoll enthält den Wechsel und wegfallende Anforderungen.

Akustische Hinweise sind standardmäßig aus. Nur auf einem dafür vorgesehenen Browser die Tonfreigabe der Phase und anschließend „Alarmton“ aktivieren. Der kurze Ton für Fehler und kritische Meldungen verwendet das Audioausgabegerät des Browsers. Vorab getrennt vom Showton testen. Ohne Browser laufen Messungen und Alarmbewertung weiter, ohne akustische Ausgabe.

## Systemcheck

1. **Systemcheck** öffnen und die Zielphase wählen. Die aktive Betriebsphase bleibt unverändert. „Vorabprüfung starten“ bewertet die jüngsten verfügbaren Messwerte. Für Sony wird vor der Show standardmäßig Bereitschaft und während der Show laufende Aufnahme erwartet.
2. Ergebnisse filtern, Zeitstempel prüfen und bei Bedarf „Abweichungen neu prüfen“ wählen. Das verwendet die jüngsten Ergebnisse der regulären Prüfschleife. Bereits bestandene Ergebnisse bleiben auf dem vorherigen Stand. Für eine vollständige aktuelle Prüfung einen neuen Lauf starten.
3. Unter **Phasen → Manuelle Prüfpunkte** Vorlagen mit Beschreibung, Verantwortlichen, Priorität und Zielphasen pflegen. Jeder Lauf erhält eigene offene Punkte. Status und Kommentar pro Punkt bestätigen. Überspringen erfordert eine Begründung.
4. Sobald alle manuellen Punkte bearbeitet sind, den Lauf abschließen. Abschluss dokumentiert den Befund und erteilt keine Freigabe. Unter Historie abgeschlossene Läufe ansehen, als PDF exportieren oder eine neue Prüfung mit den aktuellen Regeln starten. Bei parallelen Änderungen „Neu laden“ verwenden.
5. Die Karnevalsvorlage enthält 26 Vorabpunkte für Systemcheck, Einlass und Show sowie einen zusätzlichen Abschlussprüfpunkt. Zur Probe die separate Demo auswählen, die passende Phase wählen und das Szenario im Demo-Menü einstellen. „Automatisch“ kehrt zum wechselnden Demoablauf zurück.

## Alarmierung ab 0.4

Die Auswahl einer Produktion erteilt keine Netzwerkfreigabe. Unter Produktionen den Zustand Aktiv ausdrücklich bestätigen. Entwurf, Pausiert und Archiviert verhindern neue Prüfungen. Die Demo bleibt simuliert.

Über Alarm rechts oben im Browser Ton nur nach Prüfung des Audio-Routings freigeben. Lautstärke, Stufen, statischer Rand, lokale Stummschaltung und Wiederholung gelten je Browser. Ein Test ändert keine Protokolle. Kritische Meldungen einzeln bearbeiten. Im Störungsprotokoll kann die angezeigte Auswahl global quittiert werden. Eskalationsfrist und Protokollierung von Hinweisen unter Phasen einstellen. Null Sekunden deaktivieren die Eskalation.
