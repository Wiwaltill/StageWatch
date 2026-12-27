# Produktion als Vorlage und JSON-Datei

Unter **Produktionen** öffnet ein Administrator „Produktion kopieren, exportieren oder importieren“. Als Quelle gilt die oben ausgewählte Produktion. Bei mehreren Veranstaltungen zuerst den angezeigten Namen prüfen.

- **Kopieren** legt aus der ausgewählten Produktion unter einem neuen Namen eine Vorlage ohne Störungshistorie an.
- **Exportieren** lädt eine lokale JSON-Datei. Über die zusätzliche Option kommen ausschließlich bereits beendete Störungen mit Zeitstempeln, Grund, Phase, Ende und eventueller Quittierung hinzu.
- **Importieren** legt eine neue Produktion aus einer StageWatch-Datei an. Das Namensfeld überschreibt bei Bedarf den Namen aus der Datei. Bei einem Konflikt einen freien Namen wählen. Ein bestehender Eintrag wird nie ersetzt.

Reale Produktionen starten als Entwurf in ihrer konfigurierten Startphase. Vor der Aktivierung Netzwerkadressen, Bezugssysteme, Quell-IDs und Erwartungen kontrollieren. Auf einem neuen Mac müssen Anmeldedaten und lokale Profile separat eingerichtet werden. Eine Demo bleibt eine aktive, ausschließlich simulierte Produktion. Der aktuelle Demo-Zustand und der Timecode-Bedarf werden zurückgesetzt.

## Inhalt und Datenschutz

Übernommen werden Geräte einschließlich Gewerken, Standorten und Prüfungen, Adressen, Netze, Abhängigkeiten, Signalwege, Schwellwerte, Phasen, Erwartungsregeln, Checklisten, Topologie und gespeicherte Dashboard-Layouts. Referenzen auf Geräte bekommen neue lokale IDs. Layoutpositionen, Widgets und Einzelregeln für zwischenzeitlich entfernte Geräte entfallen beim Export. Historische Störungen solcher Geräte behalten den gespeicherten Anzeigenamen und verwenden intern ID 0. Die Systemmeldungen behalten ihre negativen Kennungen.

Konten, Anmeldeinformationen, SNMP-Profile, Sitzungen, Tokens, sonstige Präferenzbereiche, laufende Störungen, Stummschaltungen, Messwerte, abgeschlossene Systemchecks, PDFs, Auditprotokoll und Phasenwechselhistorie gehören nicht zum Format. Ausschließlich explizit aufgeführte nicht geheime Adapteroptionen werden exportiert. Variablenzuordnungen mit zugangsdatenähnlichen Namen entfallen. Bei erkennbaren Zugangsdaten in Freitexten bricht der Transfer ab. Namen und Beschreibungen niemals für Geheimnisse verwenden. Unbeschriftete vertrauliche Texte sind nicht zuverlässig erkennbar. Exportdateien enthalten interne Netzwerkdetails und können Namen von Verantwortlichen enthalten. Vertraulich aufbewahren. Für eine vollständige Wiederherstellung ist die separate Datenbanksicherung vorgesehen.

## Schnittstelle und Prüfung

| Aufruf | Verhalten |
|---|---|
| `GET /api/transfer/{pid}` | Download von `StageWatch-{pid}.json`. Optional `?history=true`. |
| `POST /api/transfer/import?name=…` | UTF-8-JSON als Request-Body, Name optional. |
| `POST /api/transfer/{pid}/copy?name=…` | Kopie mit neuem Namen. |

Die Formatkennung lautet `StageWatch.Produktion`, derzeit Version 1. Implementierung und Feldschema stehen in [backend/transfer.py](../backend/transfer.py). Ein Import akzeptiert höchstens 8 MiB, 2.000 Geräte, 128 Phasen, 5.000 Prüfpunkte und 20.000 abgeschlossene Störungen. Die Prüfung umfasst u. a. Versionskennung, doppelte JSON-Schlüssel, zulässige Felder und Adapter, Kamera- und TV-Schutz, Demo-Isolation, Quelltypen, Netzreferenzen, Zyklen, Zeitstempel, endliche Grenzwerte und Layoutverweise. Für gespeicherte Dashboards wird das Widget-Schema benötigt. Das Anlegen ist transaktional. Fehler beim Schreiben rollen die gesamte neue Produktion zurück. HTTP 409 signalisiert Namenskonflikte, HTTP 413 zu große Uploads und HTTP 422 nicht unterstützte oder ungültige Daten.

Die Tests in [tests/test_transfer.py](../tests/test_transfer.py) verwenden eine temporäre In-Memory-Datenbank, synthetische Daten und die Anmeldung des Testclients. Sie prüfen Kopie und Export/Import, Referenzen, optionale Historie, Anmeldeschutz, fehlerhafte Eingaben und einen provozierten Schreibfehler.
