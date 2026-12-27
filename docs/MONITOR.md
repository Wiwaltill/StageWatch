# Monitor und Browserprüfung

Über die vier aufklappbaren Gruppen zu Übersicht, Monitoring, Produktion und System wechseln. Mit dem StageWatch-Schriftzug zum Dashboard zurückkehren. Die Produktionsauswahl wirkt nur im jeweiligen Fenster. Zum Wechsel der überwachten Produktionen im Menü Produktion die Produktionsverwaltung öffnen.

Mit **Zahnrad → Monitoring-Modus** die Navigation ausblenden. Die Kopfzeile zeigt Produktion, Phase, aktuelle Seite, Verbindung, Uhrzeit und den Zeitstempel der letzten Servermeldung. Die Daten einzelner Geräte können älter sein. Der Browser versucht, Vollbild und die Bildschirm-Wachhaltefunktion zu aktivieren. Das Sonnensymbol bestätigt eine aktive Sperre gegen Bildschirmabschaltung. Wenn Vollbild vom Browser abgelehnt wird, bleibt die Monitoransicht im Fenster aktiv. Die rechte Schaltfläche beendet die Ansicht.

Die optionale Rotation wechselt alle 20 Sekunden zwischen Dashboard und den Monitoring-Seiten. Kritische Ereignisse und ein Ausfall der Verbindung unterbrechen den Wechsel. Die Auswahl wird für diesen Browser gespeichert. Für eine große Anzeige ein eigenes [Layout](WIDGETS.md) mit wenigen Widgets anlegen. Vor der Veranstaltung mit dem vorgesehenen Anzeigekonto prüfen.

## Automatisierte Sichtprüfung

Nach dem Frontend-Build auf einer Testmaschine aus dem Repository ausführen.

```sh
python -m pip install playwright==1.56.0
python -m playwright install chromium
python -m bench.browser
```

Alternativ einen installierten Chrome über --chrome mit dem vollständigen Pfad zur ausführbaren Datei wählen. Der Test startet auf einem freien lokalen Port mit einer temporären, leeren Datenbank. Er registriert ein zufälliges Testkennwort, öffnet Dashboard und Monitor bei neun Bildschirmgrößen und alle Menüziele bei drei davon. Er prüft Seitenbreite, Leisten, Bedienelemente, Laufzeitfehler, das Speichern eines Widgets über einen Neustart der Seite, die Karneval-Vorlage im Entwurf und die Warnung beim Serverstopp. Die Screenshots unter dist/screens dienen dem Sichtvergleich. Die Tests ersetzen keine Abnahme unter iPadOS und keinen Pixelvergleich mit einem freigegebenen Referenzbild.


Auf dem Mac sind Monitoring-Modus und Vollbild unabhängig. **⌃⌘F** wirkt ausschließlich auf das ausgewählte Fenster. Über **⌘N** eine zweite Ansicht öffnen. Im Standarddashboard nach einem Druck auf das Layoutsymbol ein anderes Layout für dieses Fenster wählen. Der Klick auf die Phasenfläche zeigt den vollständigen Phasenstreifen. Nach einem Monitorwechsel das Fenster im Menü **Fenster** suchen und auf die vorgesehene Ausgabe ziehen.

`python -m bench.native` prüft AppKit und WKWebView separat mit einem temporären Server. Das Argument für die eingebettete Serverdatei steht in der [Installationsanleitung](INSTALLATION_MACOS.md). Die Aufnahme erfasst den WebKit-Inhalt. Die Titelleiste und die physische Displayausgabe gehören zur manuellen Abnahme.
