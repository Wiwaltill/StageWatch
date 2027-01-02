# M4250 und Topologie · 0.6

## Lokales SHA512- oder SHA-Leseprofil ohne Verschlüsselung

- M4250 akzeptiert dieselbe MAC in weiteren VLAN-Netzen, wenn die Management-IP eindeutig zur hinterlegten MAC gehört. Bei weiteren Treffern im Management-Subnetz bleibt der SNMP-Zugang gesperrt. Automatischer IP-Wechsel und Magewell bleiben unverändert.

Unter **Produktion → Integrationen → Netgear M4250 · SNMPv3-Zugangsdaten** als lokaler Administrator für jedes Gerät den SNMP-Lesebenutzer und das Authentifizierungspasswort eingeben. Das Verfahren des Switch-Kontos auswählen. SHA512 ist die Vorgabe für neue Profile. SHA bezeichnet SHA-1. Beide arbeiten mit Encryption None (authNoPriv) in einem vertrauenswürdigen Netz verwenden. Die SNMP-Nutzdaten sind unverschlüsselt. Passwörter mit 8–255 druckbaren ASCII-Zeichen ohne Leerzeichen werden unterstützt. Speichern hat Vorrang vor einem externen Profil. Entfernen stellt die vorherige Konfiguration wieder her.

StageWatch speichert das Passwort wiederherstellbar mit Dateirechten 0600 außerhalb der Datenbank unter StageWatch-Credentials, gebunden an Produktion, Geräte-ID und normalisierte MAC-Adresse, ohne MAC weiterhin IP. FileVault verwenden. Für SHA512 verwendet StageWatch PySNMP mit USM HMAC-SHA-512-384 und numerischen GET-Abfragen. Nur für SHA-1 liest Net-SNMP ein temporäres privates Profil. Es gibt keinen automatischen Wechsel auf ein schwächeres Verfahren. Keine Geheimnisse in Prozessargumenten oder Exporten. Vor Gerätewechsel oder Änderung der MAC den Zugang entfernen. Ohne Desktop-Datenordner nur flüchtige Speicherung.

Während der aktiven Überwachung liest StageWatch zunächst die Systemwerte. Bei leerem ifIndex-Feld folgen höchstens zwei zusätzliche GET-Gruppen für ifName und ifDescr der Indizes 1 bis 24. Nur vollständige eindeutige Zuordnungen von 0/1 bis 0/12 oder 1/0/1 bis 1/0/12 werden übernommen. Bei nicht erkanntem Format die zwölf Indizes manuell hinterlegen. Die automatische Zuordnung wird je Abfrage neu ermittelt. PoE bleibt separat zu bestätigen.

## Externe Profile und manuelle Zuordnung

Im Geräteeditor unter **Meldungen, Wartung und weitere Optionen → Erweiterte Switch-Einstellungen** sind die technischen Felder bei Bedarf verfügbar.

1. Im isolierten Netz die tatsächliche Management-IP und das Routing zum Switch bestätigen. Im Geräteeditor die Prüfung M4250 wählen. Die lokale Implementierung verwendet den unter macOS geprüften Net-SNMP-Client /usr/bin/snmpget mit UDP 161. Es gibt keine automatische Suche und keine Schreiboperationen.
2. Pro Host ein Net-SNMP-Profil unter `~/.stagewatch/snmp/<IPv4>/snmp.conf` anlegen. Alle drei Verzeichnisse müssen dem ausführenden Benutzer gehören und Modus 0700 haben, die Datei 0600. Keine Symlinks. Zugangsdaten ausschließlich dort oder über die Net-SNMP-Schlüsselablage hinterlegen. Die Datei enthält vertrauliche Daten. FileVault verwenden und nicht ins Repository übernehmen. StageWatch übergibt ausschließlich den Profilpfad an den Systemclient.
3. SNMPv3 authPriv mit eigenem Nutzer und reiner Lesesicht bevorzugen. Net-SNMP verwendet defSecurityName, defAuthType, defPrivType sowie die lokal konfigurierten Schlüssel oder Passphrasen. SNMPv2c mit defCommunity nur im abgeschotteten Netz verwenden. Die vom Switch und der lokalen Net-SNMP-Version gemeinsam unterstützten Verfahren prüfen. Keine Herabstufung durch StageWatch.
4. Über die freigegebene Verwaltungsansicht die Zuordnung zwischen physischen Anschlüssen und IF-MIB ifIndex verifizieren. Im Formular zwölf eindeutige Indizes in der Reihenfolge der aufgedruckten Ports eintragen. Das verhindert eine fälschliche Zuordnung von OOB-, VLAN- oder virtuellen Interfaces. Optionale Pflichtports lösen bei explizitem Linkverlust eine Betriebsstörung aus. Ohne bestätigte Zuordnung keine Portdaten.
5. Die Power-Ethernet-Option setzt PSE-Gruppe 1 und bestätigte PoE-Indizes 1 bis 8 voraus. Gegen die Firmware und den Switch selbst prüfen. Unbestätigte Werte bleiben leer. Das Intervall ist die Mindestpause zwischen zwei Erfassungen, 5 bis 25 Sekunden. Mit manueller Portzuordnung benötigt eine Abfrage maximal sieben GET-Gruppen pro Switch, ohne Wiederholung. Für die aktivierte Nachbarerkennung kommen begrenzte GETBULK-Abfragen hinzu.
6. Unter Monitoring → Netzwerk erscheint die Topologie automatisch. Der Baum ordnet Geräte unter ihrem Switch nach Port. Die beschrifteten Linien darüber zeigen die verbundenen Ports an beiden Kabelenden. Die Linienfarben unterscheiden parallele Kabel. Die Portfarbe steht für den Linkstatus, das Blitzsymbol für den gemessenen PoE-Verbrauch. Auf schmalen Bildschirmen lässt sich der Baum seitlich verschieben. Sie zeigt bestätigte Verbindungen zwischen Switches einmal pro Portpaar, wenn beide LLDP-Meldungen anhand eindeutiger Systemnamen und Portnummern zusammenpassen. Alte Layouts bleiben gespeichert und beeinflussen diese Ansicht nicht. Logische Abhängigkeiten und Geräte ohne eindeutigen Port stehen separat unter den Switches. Der Portverlauf enthält bis zu 30 Messungen seit Öffnen dieser Ansicht.

## Quellen und Grenzen

Die [Herstellerbeschreibung der Portgruppen](https://docs.enterprise.netgear.com/en/switches/fully-managed-switches/m4250/hardware-installation-guide/hardware-overview/hardware-descriptions-of-the-8-port-poe-and-poe-models/back-panel-of-the-8-port-poe-and-poe-models) und die [Spezifikation GSM4212P](https://docs.enterprise.netgear.com/en/switches/fully-managed-switches/m4250/user-manual/software-default-settings-and-hardware-specifications/model-specific-hardware-technical-specifications/model-m4250-10g2f-poe-sku-gsm4212p) dokumentieren PoE+ 1–8, Kupfer 9–10 sowie SFP 11–12. Die Grafik stellt diese zwölf Anschlüsse schematisch dar. Die genaue Position und Firmware-Zuordnung am realen Gerät abgleichen.

Das [NETGEAR-Handbuch](https://www.downloads.netgear.com/files/GDC/M4250/M4250_UM_EN.pdf) beschreibt öffentliche und herstellerspezifische MIBs. StageWatch liest SNMPv2-MIB, [IF-MIB](https://www.rfc-editor.org/rfc/rfc2863), EtherLike-MIB und optional [POWER-ETHERNET-MIB](https://www.rfc-editor.org/rfc/rfc3621). Die tatsächlich angebotenen Spalten hängen von Firmware und SNMP-Sicht ab. Temperatur, Lüfter, CPU und Speicher sind offen. Modell und Firmware erscheinen nur als gemeldeter sysDescr-Text. Die Portnamen und das gesetzte VLAN sind kein Beleg für die reale Verkabelung.

Automatisiert geprüft sind synthetische Antworten, fehlende OIDs, lokale Profilrechte, Begrenzung der Frequenz, bekannte Pflichtportausfälle, RX/TX getrennt in Vollduplex und Verwerfen von sprunghaften Messintervallen. Vor der Freigabe mit beiden M4250 die CLI-Ausgabe, Indexzuordnung, Linkwechsel, Neustart, PoE und gleichzeitigen AV-Verkehr beobachten. Fehlende oder sinkende 64-Bit-Zähler, geänderte Geschwindigkeit und Diskontinuität liefern kein positives Intervallergebnis.

## Automatische Zuordnung und Leistung

Beim M4250-10G2F-PoE+ mit lokalem SHA512-Leseprofil ist die automatische Portzuordnung standardmäßig aktiv. Explizit manuell gesetzte Einstellungen bleiben unverändert. Für die Leistung die bestätigte PSE-Gruppe 1 wählen. Unter Monitoring → Netzwerk die Zeilen prüfen. Die Wattzahl gehört dem gesamten Port. Für die Ports 1–8 wird [agentPethOutputPower](https://mibs.observium.org/mib/NETGEAR-POWER-ETHERNET-MIB/) von Milliwatt in Watt umgerechnet. Fehlende Werte bleiben leer. Das Gesamtgerät meldet unabhängig davon ganze Watt.

Die Abfrage verbindet die VLAN-MAC-Tabelle mit Bridge-Port, ifIndex, lokalen ARP-Einträgen und LLDP. Sie liest keine Endgeräte zusätzlich aus. Nur eindeutige Treffer aus der gleichen Produktion werden live zugeordnet. Nur bei getrenntem Link zeigt „zuletzt“ das letzte eindeutig erkannte Gerät an diesem Port. Jede neue bestätigte Gerätezuordnung ersetzt die vorherige dauerhaft. Die Historie bleibt lokal je Produktion und Switch gespeichert. Eine alte automatische Zuordnung aus dem Geräteformular dient nicht als Ersatz. Manuelle Zuordnungen gehen vor. Bei aggregierten Verbindungen werden die physischen LLDP-Nachbarn separat angezeigt. MAC-Adressen allein beweisen keine direkte Verkabelung. Rohdaten der Tabellen werden nicht gespeichert.

## LAG und VLANs

VLAN-Badges bleiben einzeilig. Topologie und Portdetails zeigen durchgängig Nummer, verfügbaren Namen und T oder U, etwa „30 · NDI · U“. T steht für getaggt und U für ungetaggt. Bei langen Namen bleibt die ID sichtbar. Der Mauszeiger über dem Badge zeigt den vollständigen Namen und das verfügbare Tagging. Mehrere Badges können sich auf mehrere Zeilen verteilen.

Die Farbfelder verwenden eine feste Zuordnung nach VLAN-ID aus der NETGEAR-Profilansicht. VLAN 1 ist schwarz, 10 rot, 20 hellblau, 30 grün, 40 blau, 50 magenta, 60 orange und 70 gelbgrün. Andere IDs erhalten eine neutrale Kontur. Die VLAN-Zugehörigkeit kommt vom Switch. Farbänderungen in der AV-Oberfläche werden nicht synchronisiert. Bei unbekanntem Tagging entfällt der Buchstabe.

„Auto LAG“ fasst in der Topologie die VLAN-Liste eines aktiven LAG-Ports zusammen, wenn beide Switches einander über LLDP am passenden Port melden. Die Bezeichnung ist eine Kurzform für diese Verbindung. Sie bestätigt keinen bestimmten Konfigurationsmodus. Die Portdetails zeigen weiterhin LAG-Nummer und VLANs.

Mit SHA512-Leseprofil und Portzuordnung liest StageWatch die aktuellen VLAN-Mitgliedschaften und die ungetaggten Ports über Q-BRIDGE-MIB. Die Anzeige nennt ID und verfügbaren Namen. Fehlt die zweite Tabelle, entfällt die Kennzeichnung des Taggings. Die Gruppenmitglieder verwenden den Bridge-Port des Aggregats. Diese Angaben beschreiben die Switch-Konfiguration, keine Prüfung der Endgeräte oder des DHCP-Dienstes.

Die Anzeige „Haupt-Mac“ erfordert am aktiven Port eine Übereinstimmung der LACP-Systemkennung und Portnummer mit dem ausgewählten, weiterleitenden Partner von bond0. Die Anzeige folgt dem jeweiligen Adapter. Fehlende Daten bestätigen keine Verbindung.

## Stream Decks an Network Docks

Bei bestätigtem Gerätewechsel am aktiven Port entfällt der bisherige automatische Eintrag an diesem Anschluss. Das Gerät bleibt im Bestand und erscheint ohne neue Zuordnung unter „Ohne eindeutigen Port“. Manuelle Einträge bleiben sichtbar. Die Deck-Anzeige funktioniert auch bei mehreren Einträgen.

Die Topologie zeigt alle zwölf Ports je M4250. Freie getrennte Ports erscheinen grau. Bei fehlenden Messwerten steht „Unbekannt“. Die Endpunkte von Switch-Verbindungen bleiben zusätzlich zur gemeinsamen Leitung sichtbar.

Unter dem Port erscheint das Network Dock und darunter das per Companion zugeordnete Stream Deck. Der Baum übernimmt die bereits synchronisierten Geräteabhängigkeiten. Die Anzeige löst keine zusätzliche Abfrage aus. Ohne eindeutige Dock-Abhängigkeit und bei lokalem USB-Anschluss gibt es keinen Deck-Ast. Bei fehlendem Port steht das Dock mit Deck unter „Ohne eindeutigen Port“.

„Verbunden“ und „Offline“ beziehen sich auf die Companion-Oberfläche. Bei fehlenden oder veralteten Messungen steht dort „Unbekannt“. Die Wattzahl gehört weiterhin zum gesamten Switchport.
