# Betriebsgrenzen

Eine laufende lokale Instanz ist keine Freigabe für den Showbetrieb. Nur freigegebene Einzelziele verwenden. Nicht bestätigte Gerätefunktionen müssen manuell geprüft werden. Keine zusätzliche Kamera-Sitzung, keine NDI-Decoder für das Monitoring. Geräteabnahmen, Mehrstundenlauf, Signierung und reale iPad-Prüfung gesondert dokumentieren. Weitere Grenzen stehen in [Schnittstellen](SCHNITTSTELLEN.md).

## Kandidat 1.1.0-rc.1

Die [Desktopprüfung](DESKTOP_REPORT.md) verwendet verdeckte Fenster und einen isolierten Datenbestand. Fokus bei parallel laufenden Showprogrammen, physischer Bildschirmwechsel, Vollbildübergänge, macOS-Mitteilungen und tatsächlich hörbare Ausgabe sind noch vor Ort zu prüfen. Bei betriebsbedingt unterbrochener Netzwerkverbindung sind die Werte erst nach einem gesunden neuen Puls wieder belastbar. Die systemweite Audioausgabe anderer Browserprofile und iPads ist unabhängig.

## Weiterhin gültige Grenzen aus 1.0.0-rc.1

- Der Quellstart und die Mac-App verwenden verschiedene Datenordner. Die App übernimmt den Entwicklungsbestand nicht automatisch. Ein Import legt eine neue Produktion an. Aktuelle Anmeldungen werden bei einem Neustart ungültig. Eine Sitzung läuft höchstens zwölf Stunden.
- Direkter LAN-Zugriff erfordert ein vertrauenswürdiges TLS-Zertifikat und die lokale IPv4 des Mac. Reale Zertifikatskette, WLAN-Wechsel, iPadOS, macOS-Autostart, Gatekeeper und Ruhezustand sind noch zu testen. Das Testpaket ist ad hoc signiert. Developer-ID-Signierung und Apple-Notarisierung sind ausstehend.
- Der Test prüft Browserlayout und Screenshotabmessungen. Ein Pixelvergleich mit freigegebenen Referenzen fehlt. Einige Konfigurationsoberflächen bleiben für eingeschränkte Rollen sichtbar. Der Server blockiert nicht erlaubte Änderungen.
- Die SQLite-Historie kann wachsen. Die Live-Ansicht begrenzt die regulär übertragenen abgeschlossenen Ereignisse auf 1000 und bietet Nachladen an. Manuelle Sicherungen und Sicherungen vor der Wiederherstellung benötigen eigene Aufbewahrung. Die Wiederherstellung pausiert die Serverarbeit und braucht Speicher für eine vorbereitete Kopie.
- Das Lastprofil verwendet synthetische Transporte und drei lokale Browser. Es belegt keine Stabilität über eine gesamte Vorstellung. Keine Aussage über die Gleichzeitigkeit aller realen Herstellerprotokolle.
- SNMP verlangt installierte Net-SNMP-Werkzeuge und lokale Profile je IP. Private OIDs, PoE-Telemetrie und Portreihenfolge sind firmwareabhängig. Das Netzwerkmodell beruht auf manuellen Zuordnungen. Ein verlorener Ping ist kein vollständiger Beleg für einen VLAN-Ausfall.
- Bei Sony und Hisense stehen nur veröffentlichte Companion-Werte zur Verfügung. Beim direkt verbundenen ATEM fehlen je nach Firmware eindeutige ISO-, Datenträger- und Betriebsbereitschaftswerte. Ein laufender Zähler bestätigt keine verwertbare Aufnahme. Für die optische Kontrolle der Decoder bleibt ein Mensch erforderlich.
- Multiview-Metadaten brauchen eine lokal freigeschaltete Schnittstelle. Separate Leserechte und zusätzliche Senderdaten erfordern Änderungen im Referenzprojekt. Keine Änderungen anderer Repositories. Eine laufende QLab-Instanz belegt keinen NDI-Ausgang.
- grandMA3-Session, verwendeter Timecode-Slot, DMX-Key, genaue Midas-Clock-Synchronität, aktive Szene und vollständige Funkdiagnose bleiben je nach Datenquelle unbestätigt. Hardware- und Firmwaregrenzen sind pro Gerät in der [Matrix](HARDWARE_VALIDATION.md) festgehalten.
