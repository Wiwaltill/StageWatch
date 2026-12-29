# Alarmierung am FOH

## Alarmdialog verkleinern

Escape oder ein Klick auf den Hintergrund verkleinert einen kritischen Alarm. Die Meldung bleibt unquittiert, die Toneinstellungen bleiben unverändert. „Alarm öffnen“ zeigt die Details erneut. Neue kritische Meldungen öffnen den Dialog automatisch.

## Was bei einer Meldung zu tun ist

1. **Serverstatus kontrollieren.** Bei „Serververbindung verloren“ oder „Prüfschleife gestört“ sind die Werte unsicher. Letzten Stand und Dauer ablesen, am Haupt-Mac den Server prüfen und die Geräte bis zur Wiederkehr direkt an ihren regulären Anzeigen kontrollieren. Der Browser versucht bei Verbindungsverlust die Wiederverbindung. Bei einer abgelaufenen Sitzung erneut anmelden.
2. **Produktion und Phase lesen.** Den gemeldeten Istzustand mit der konkreten Erwartung vergleichen. Den aktuellen Messzeitpunkt prüfen. Ein geändertes Phasensoll kann bei technisch unverändertem Gerät eine Meldung auslösen.
3. **Ursache eingrenzen.** Bei mehreren gleichzeitigen Ausfällen zuerst Netzreferenz, gemeinsamen Switch, übergeordneten Rechner oder Companion kontrollieren. Eine angezeigte Ursache ist eine Vermutung auf Basis der gepflegten Zuordnungen. Das betroffene Gewerk informieren.
4. **Verantwortung übernehmen.** Erst nach Kenntnisnahme quittieren. Der Eintrag bleibt bis zum Ende der Störung aktiv. Reparatur und tatsächliche Rückkehr unabhängig bestätigen. Bei eingeschränkten Konten muss ein Operator oder Administrator die Quittierung vornehmen.
5. **Verlauf sichern.** Im Störungsprotokoll Beginn, Dauer, Phase, Quittierzeit und Abschlussgrund kontrollieren. Ein Ende durch Phasenwechsel, Konfigurationsänderung oder Pausieren ist kein Nachweis einer technischen Erholung.

## Bedeutung der Anzeigen

| Stufe | Anzeige | Reaktion |
| --- | --- | --- |
| Information | Dezenter Hinweis, etwa bei einer Folgeabweichung | Beim nächsten Lageabgleich prüfen |
| Warnung | Gelber Balken | Handlungsbedarf und verbleibende Zeit prüfen |
| Fehler | Orangefarbener Rand und Meldung | Zuständiges Gewerk einschalten, Auswirkung klären |
| Kritischer Fehler | Roter Rand und priorisierter Dialog | Sofort prüfen, Verantwortung zuordnen und einzeln quittieren |
| Server- oder Überwachungsverlust | Flächige Warnanzeige mit letztem Stand und Dauer | Vorläufig auf unabhängige Kontrollen wechseln |

Ein kritischer Dialog zeigt Soll und Ist, Start, Dauer, Gewerk, Standort, mögliche Ursache, Folgegeräte und letzten erfolgreichen Abruf, soweit vorhanden. **Details** zeigt die Prüfergebnisse. Bei mehreren kritischen Meldungen mit **Weiter** wechseln. Fälle mit mehr bekannten Folgegeräten haben bei gleicher Stufe Vorrang. Die Anzeige im Alarmknopf zählt laufende kritische Störungen auch nach Quittierung.

Eine bereits beendete kritische Meldung kann zur nachträglichen Kenntnisnahme sichtbar bleiben. **Beendet** beachten und die Meldung direkt im Dialog quittieren. Bei Neubewertung nach Phasenwechsel endet die bisherige Alarmanzeige für diese Phase.

## Quittieren und stummschalten

| Bedienung | Wirkung und Reichweite |
| --- | --- |
| **Quittieren** im Dialog oder Haken im Störungsprotokoll | Markiert den betreffenden Eintrag für alle Clients. Der Gerätestatus und die laufende Ausfalldauer bleiben erhalten. |
| **Alle quittieren** | Bestätigt nach Rückfrage die aktuell ausgewählten aktiven, unquittierten Alarmmeldungen der Produktion. Ausgeblendete, stumme, bereits beendete und reine Informationsmeldungen gehören nicht zu dieser Auswahl. Der Server protokolliert Konto und IDs. |
| **Stumm** im Störungsprotokoll | Unterdrückt die Alarmanzeige und den Ton für diesen Vorfall auf allen Clients für 1 bis 1440 Minuten. Eingabe 0 hebt die Unterdrückung auf. |
| **5 min stumm** | Dieselbe befristete Unterdrückung direkt im kritischen Dialog. Nach der Frist kann die Meldung erneut erscheinen. |
| **Lokal stumm** | Unterdrückt nur den Ton in diesem Browserprofil. Optische Hinweise und andere Arbeitsplätze bleiben aktiv. |
| **Ton aus** | Beendet die Audiofreigabe dieses geöffneten Dashboards. |
| **Wartungsmodus** im Geräteeditor | Setzt die Prüfung des Objekts aus. Der technische Zustand bleibt offen. Nur für geplante Arbeiten nutzen und anschließend wieder deaktivieren. |

Ein tatsächlicher erneuter Ausfall nach abgeschlossener Erholung erzeugt einen neuen Eintrag. Alte Quittierungen und Unterdrückungen gelten nur für den vorherigen Eintrag.

## Regeln und Verzögerungen einrichten

Unter **Phasen** die gewünschte Phase öffnen. **Alarmstufe** legt die Vorgabe fest. Abweichende Stufen einzelner Regeln in **Erwartungen** eintragen. Bei mehreren verletzten Regeln zählt die höchste betroffene Stufe. Die Einordnung von Folgefehlern und bewusst optionalen Geräten kann sich davon unterscheiden.

- **Übergang** ist die Mindestzeit seit dem Phasenwechsel vor dem Auslösen einer neuen Gerätemeldung.
- **Auslösung** ist die Zeit, die eine Abweichung unverändert anstehen muss. Beide Bedingungen werden parallel geprüft. Bei zehn Sekunden Übergang und drei Sekunden Auslösung kann ein bereits beim Wechsel bestehender Fehler frühestens nach zehn Sekunden gemeldet werden. Eine erst nach neun Sekunden auftretende Abweichung frühestens nach zwölf Sekunden. Hinzu kommt die Zeit bis zur tatsächlichen Messung und Auswertung.
- **Erholung** legt fest, wie lange die Rückkehr stabil sein muss. Kurze Unterbrechungen sollen denselben Vorfall fortführen.
- **Fehler eskalieren nach** hebt einen weiterhin gleichartigen, unquittierten Fehler auf kritisch an. Die Frist beginnt mit dem protokollierten Fehler. Null deaktiviert diese Eskalation.
- **Hinweise protokollieren** steuert die Erfassung informativer Geräteereignisse. Folgealarme werden auf Hinweise abgestuft. Der technische Einzelbefund bleibt sichtbar.
- **Dashboard-Meldungen** im Geräteeditor begrenzt die hervorgehobene Anzeige je Gerät. „Nur Fehler“ schließt kritische Meldungen ein. „Aus“ wirkt auch bei kritischen Alarmen auf die Hervorhebung. Den Filter bewusst wählen.
- Grenzwerte des Haupt-Macs besitzen eigene Verzögerungen und Hysterese unter [System](SYSTEM.md). Sie werden für aktive reale Produktionen überwacht.

Nach Änderungen speichern und den Verlauf in der Demo beziehungsweise in einer abgestimmten Probe prüfen. Die Anzeige der Erwartung kann sich bereits vor dem Eintrag ins Protokoll ändern.

## Desktop und lokale Tonplanung

Über ⌘, **Alarmierung** öffnen. Ton, Lautstärke, Stufen, kritische Wiederholung, visuelle Intensität, stille macOS-Mitteilungen und Dock-Aufmerksamkeit getrennt festlegen. Der Ton ist anfangs ausgeschaltet. Erst den Ausgabeweg am Mac prüfen. Alle Fenster teilen einen lokalen Signalgeber. Gleichzeitige Meldungen führen zu einem gemeinsamen Signal. Eine Eskalation kann direkt erneut warnen. Das Quittieren und Stummschalten wirkt serverseitig. Während eine reale Produktion aktiv ist, bleiben Demo-Meldungen aus der nativen Alarmierung ausgeschlossen. Das Menüleistensymbol bleibt auch ohne Fenster aktiv. Klicks auf Mitteilungen führen direkt zur Störung.

**Monitoring → Alarmtest** oder **Zahnrad → Alarme und Test** öffnet die lokalen Testvarianten. Töne der Demo oder eines Tests können bei aktivierter Ausgabe hörbar sein. Ein echter kritischer Vorfall behält Vorrang. App-Mitteilungen bleiben stumm. Die Freigabe zur Anzeige erteilt macOS.

## Browseraudio und lokaler Test

Audio ist beim Öffnen deaktiviert. StageWatch erzeugt kurze Signale im Browser und verwendet dessen aktuellen Ausgang. StageWatch ändert weder die macOS-Audioeinstellungen noch das QLab-Routing. Ein gemeinsam genutzter Ausgang kann trotzdem in der Beschallung hörbar sein.

1. Einen Arbeitsplatz mit geprüftem, von der Show getrenntem Audioausgang wählen. Bei unklarer Zuordnung den Ton deaktiviert lassen.
2. Für den Echtbetrieb unter **Phasen** gezielt **Ton zulassen** einschalten. **Zahnrad → Alarme und Test** öffnen, Lautstärke niedrig einstellen und gewünschte Stufen wählen. Der Startwert für die Wiederholung kritischer Signale beträgt 60 Sekunden. Null schaltet die Wiederholung aus.
3. **Ton freigeben** anklicken. Den angezeigten Zustand **Freigegeben**, **Aus** oder **Blockiert** prüfen. Nach einem Neuladen oder Aufwecken die tatsächliche Hörbarkeit erneut prüfen. Optische Hinweise funktionieren auch ohne Ton.
4. Unter **Lokaler Test · ohne Protokoll** nacheinander Information, Warnung, Fehler, kritischen Fehler, Mehrfachausfall und Serververbindungsverlust prüfen. Jeder Test ist mit **TEST** gekennzeichnet. Anschließend **Test beenden** wählen. Der Testton verwendet bei freigegebenem Audio auch außerhalb der Phase und unabhängig von der Stufenauswahl die gesetzte Lautstärke. „Lokal stumm“ verhindert den Testton. Reale kritische Meldungen haben Vorrang.
5. Bei Bedarf **Statischer Rand** aktivieren. Die Einstellung zur reduzierten Bewegung des Betriebssystems wird ebenfalls berücksichtigt. Browserpräferenzen bleiben im lokalen Browserprofil erhalten. Die Audiofreigabe selbst erfordert eine Benutzeraktion.

Nach dem Schließen des Browsers endet dessen eigene Tonwiedergabe. Die Desktop-App kann unabhängig davon weiter warnen. Der Server überwacht aktive Produktionen weiter. Bei mehreren Produktionen die gewünschte Produktion an jedem Arbeitsplatz bewusst auswählen. Die hervorgehobenen Gerätealarme gehören zur jeweils angezeigten Produktion.
