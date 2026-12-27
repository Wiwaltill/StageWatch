# Individuelles Dashboard · 1.1.0-rc.1

## Arbeiten am FOH

1. Als Administrator die Produktion und das Layoutsymbol neben **Dashboard** wählen, danach **Layout bearbeiten**. Das Standarddashboard bleibt bis zum ersten eigenen Widget sichtbar.
2. Widgettyp und bei Bedarf Gerät, Messwert oder Gewerk auswählen. Mit **Widget hinzufügen** in die Vorschau übernehmen. Die Pfeile verschieben das Widget in der Lesereihenfolge. Die Breite reicht von einem Viertel bis zur ganzen Zeile. Auf kleineren Bildschirmen reduziert sich die Spaltenzahl. Der Papierkorb entfernt ein Widget aus der Vorschau.
3. Für unterschiedliche Ansichten einen Namen eintragen und **Neues Layout** oder **Als Kopie** wählen. Ein Layout in der Auswahl aktivieren und mit **Speichern** die Änderungen für die gesamte Produktion übernehmen. **Abbrechen** verwirft den Entwurf. Im Mac-Fenster wird die angezeigte Auswahl lokal wiederhergestellt. Im Browser ändert ein Administrator außerhalb des Editors die Standardauswahl der Produktion. Ein leeres Layout zeigt das Standarddashboard. **Zurücksetzen** leert nur das ausgewählte Layout und wird erst beim Speichern wirksam.
4. Vor Showbeginn **Layout sperren**. Die Sperre gilt für alle Clients. Vor Änderungen das gesperrte Dashboard als Administrator gesondert entsperren. In der Mac-App kann jedes Fenster vorhandene Layouts unabhängig anzeigen. Der Monitoring-Modus und Konten ohne Administrationsrechte zeigen keine Bearbeitungsleiste. Die Sperre betrifft ausschließlich das Dashboard.

Die Messwerte kommen aus dem bestehenden Monitoring. Das Dashboard erzeugt keine zusätzlichen Geräteanfragen. Alle geöffneten Dashboard-Ansichten derselben Produktion übernehmen die gespeicherte Anordnung beim nächsten Layoutabruf nach spätestens zehn Sekunden zuzüglich Netzlaufzeit. Während der Bearbeitung ruht dieser Abruf. Bei einem Konflikt den Entwurf abbrechen, den aktuellen Stand prüfen und die Änderungen neu anwenden.

## Inhalt der Widgets

| Anzeige | Aussage |
| --- | --- |
| Gesamtstatus und Gewerk | Funktionsfähige Geräte im Verhältnis zum vollständigen Bestand, dazu Fehler, Warnungen und weitere Zustände |
| Betriebsphase | Aktiver Phasenname und Wechselzeit |
| Aktive Störungen und Kritische Fehler | Anzahl laufender Meldungen, offene Quittierungen und jüngstes betroffenes Gerät |
| Recording | Bestätigte REC-Rückmeldungen der aktuell erforderlichen Recorder. Geschätzte Zeiten und Medienstatus stehen auf der Recording-Seite. |
| Timecode | Zuletzt gemessener Zeitcode der ersten aktuell bestätigten Quelle einschließlich Messzeit. Für Verlauf und Sprünge die Fachansicht öffnen. |
| CPU, GPU und Arbeitsspeicher | Auslastung des StageWatch-Servers in Prozent, falls verfügbar |
| Netzwerkdurchsatz | Empfang und Versand am Server in Mbit/s, aggregiert über aktive en-Schnittstellen des Mac |
| Switchstatus | Aktuell auslesbare M4250 und unterbrochene Pflichtports |
| Funkübersicht | Erreichbare Shure QLX-D-Empfänger und kleinste gemeldete Akkubalkenzahl |
| Signalwege | Bestätigte Eingangsdaten und Fehler der konfigurierten Decoder. Das Endbild wird am Ziel separat geprüft. |
| Systemcheck | Letzter Systemcheck bzw. Zahl offener manueller Aufgaben im laufenden Check |
| Show-Timer | Online-Clients der ersten bestätigten Timer-Instanz |
| Gerät | Technischer Status, Phasenauswertung und Zeitstempel |
| Messwert | Eindeutiger skalarer Wert eines Geräts. Unbekannte, mehrdeutige oder veraltete Werte werden als offen markiert. |

## API und Speicherung

`GET /api/widgets/{pid}` liefert `settings` und `revision` für die Produktions-ID. `POST /api/widgets/{pid}` erwartet dasselbe Format mit der zuletzt gelesenen Revision. Eine veraltete Revision ergibt HTTP 409. Bei aktiver Sperre ist nur das isolierte Setzen von `locked` auf false erlaubt. Andere Änderungen ergeben HTTP 423. Änderungen werden mit Zeit, Produktions-ID und Konto protokolliert.

Die SQLite-Tabelle `preferences` speichert pro Produktion im Abschnitt `dashboard` das folgende Format. Dieses Beispiel enthält keine Live-Werte.

```json
{
  "active": "FOH",
  "locked": false,
  "layouts": [
    {
      "name": "FOH",
      "widgets": [
        {"kind": "Betriebsphase", "target": "", "size": 1},
        {"kind": "Aktive Störungen", "target": "", "size": 2},
        {"kind": "Recording", "target": "", "size": 1}
      ]
    }
  ]
}
```

Bis zu 16 eindeutig benannte Layouts mit je bis zu 48 Widgets. Die Reihenfolge im Array entspricht der Lesereihenfolge. Das Ziel ist bei **Gerät** die Geräte-ID als Text, bei **Messwert** die ID mit Doppelpunkt und Messwertschlüssel, bei **Gewerk** dessen Name. Bei den übrigen Typen ist das Ziel leer. Die Validierung prüft Produktionszugehörigkeit, Namen, Breiten und Zieltypen. Nach Löschen eines Geräts das zugehörige Widget entfernen. Die Produktionsübertragung ordnet Geräte-IDs neu zu und überspringt entfernte Geräte.

Automatisierte Abdeckung in `tests/test_widgets.py` und `tests/test_transfer.py`. Vor der Veranstaltung mit zwei Browsern Layoutwechsel, Aktualisierung, konkurrierende Bearbeitung, Layoutsperre, Monitoring-Modus und Lesbarkeit am vorgesehenen Monitor und iPad prüfen.
