# Show & Timecode · 0.9.0

Pro Signal oder Gerät die Prüfung in der Geräteverwaltung wählen. Nur aktive reale Produktionen außerhalb der Wartung empfangen Daten. Keine automatische Einrichtung von Sendern oder MIDI-Routen. Die Live-Seite ruft zweimal pro Sekunde ausschließlich die letzten Empfängerdaten beim StageWatch-Server ab. Das Alarmmodell nutzt die normalen Prüfrunden und erkennt deshalb keine beliebig kurzen Aussetzer.

## QLab 5

Geräteadresse des Macs, TCP-Port (Standard 53000) und optional exakten Workspace-Anzeigenamen oder ID eintragen. Das [QLab OSC Dictionary](https://qlab.app/docs/v5/scripting/osc-dictionary-v5/) beschreibt den SLIP-Transport und die folgenden Abfragen ohne Argumente. StageWatch liest zuerst `/workspaces`. Nur bei genau einem Treffer und syntaktisch zulässiger ID folgen unter `/workspace/{id}` die Abfragen `/currentCueList`, `/runningCues/shallow`, `/cue/playhead/number` und `/cue/playhead/name`. Die Antworten müssen zur Anfrage passen. Bei hinterlegtem Code erfolgt zuvor auf derselben TCP-Verbindung die Anmeldung über `/workspace/{id}/connect` mit einem OSC-String. Keine Steuerung oder Abonnements.

Die Nummer der aktuellen Liste bzw. des Carts, bis zu 24 parallel laufende Cues und die am Playhead bereitstehende Cue beschreiben den beobachteten Zustand. Eine leere Liste laufender Cues beweist weder einen Fehler noch einen komplett gestoppten Workspace. Ein abweichender erwarteter Workspace löst eine Warnung aus. Ein verweigerter Zugriff bleibt sichtbar. Keine automatische Aussage über Cue-Fehler, Pausezustand oder Ausgabequalität. Bei Passcodeschutz kann nur die Workspace-Liste lesbar sein. Zugriffsschutz beibehalten.

### Unnummerierte Cues

QLab kann im OSC-Umschlag den Playhead und in der JSON-Antwort die interne Cue-ID nennen. StageWatch vergleicht Workspace und Feld und übernimmt Nummer und Namen nur für denselben Cue-Pfad. Bei leerer Nummer erscheint „Ohne Nummer“. Der optionale Playhead-Abruf erhält höchstens 600 ms innerhalb des bestehenden Zeitlimits. Ein Wechsel während der Abfrage oder eine fehlende Antwort entwertet die bereits gelesene Cue-Liste nicht.

### QLab-Passcode für den lokalen Mac

1. Im QLab-Workspace unter **Workspace Settings → Network → OSC Access** einen eigenen vierstelligen Passcode für StageWatch anlegen. Nur **View** einschalten. **Edit**, **Control** und bestehende Freigaben unverändert lassen, für den neuen Code keine Steuer- oder Bearbeitungsrechte vergeben.
2. In StageWatch als lokaler Administrator unter **Geräteverwaltung → QLab → QLab 5 · OSC über TCP** die Prüfung **QLab OSC** mit `127.0.0.1` und dem QLab-Port (üblicherweise 53000) speichern. Bei mehreren offenen Workspaces den eindeutigen Namen oder die ID eintragen. Das Gerät muss in der aktiven realen Produktion außerhalb der Wartung sein.
3. Das gespeicherte Gerät öffnen, den angezeigten Workspace prüfen und bei Bedarf **Status aktualisieren** wählen. Vier Ziffern eingeben und **Passcode speichern** drücken. Diese Schaltfläche speichert sofort und unabhängig vom Geräteformular. Unter **Licht und Timecode** nach der nächsten Prüfung die Cue-Daten kontrollieren.
4. Bei ausdrücklicher Ablehnung den Code und das View-Recht prüfen. Bei unbestätigter Anmeldung nach dem Update den vorhandenen View-Code einmal neu speichern. In beiden Fällen pausieren automatische Anmeldeversuche bis zur erneuten Eingabe. Bei Wechsel des Workspaces die neue Zuordnung prüfen. **Passcode entfernen** löscht die lokale Zuordnung. Vor Änderung von Port oder Workspace-Vorgabe den bisherigen Code entfernen.

Die Desktop-App speichert den Code separat im privaten Zugangsdatenordner des Benutzers (Dateirechte 0600, unverschlüsselt). Er fehlt in Projekt, Export und Datenbanksicherung. Beim Start aus dem Quellcode bleibt er nur bis zum Serverneustart erhalten. Für entfernte QLab-Rechner steht die Passcode-Funktion wegen unverschlüsselter OSC-Übertragung nicht zur Verfügung.

## ArtTimeCode

Als Geräteadresse die IPv4 des konfigurierten Senders, als Empfangsziel eine freie IPv4 des StageWatch-Servers oder die gerichtete Broadcast-Adresse des lokalen Netzes und optional Stream-ID (Standard 0) wählen. Für die Abnahme Unicast auf diese Adresse verwenden. Bei Broadcast bleiben Sender und Ziel verschieden. Die Suche prüft auch gerichtete Broadcast-Adressen und nutzt bereits laufende StageWatch-Empfänger mit, ohne die Filter der Live-Anzeige zu ändern. Auf einem Rechner mit produktivem Art-Net-Empfänger einen getrennten Empfangsrechner bevorzugen. Kein Wildcard-Bind, kein Port-Sharing, kein Versand. Ein bereits belegter UDP-Port 6454 wird gemeldet. Die Prüfung deaktivieren, bevor eine andere Anwendung dieselbe Adresse benötigt. Maximal zwölf aktive Empfangskonfigurationen einschließlich MIDI und grandMA3.

Ausgewertet werden 19-Byte-Pakete gemäß [Art-Net 4, ArtTimeCode](https://art-net.org.uk/downloads/art-net.pdf#page=65). Unpassende Absender, Stream-IDs und ungültige Zeitwerte werden verworfen. Unterstützt sind 24, 25, 29,97 Drop-Frame und 30 fps. Die Zuordnung der lokalen IPv4 zur Netzwerkschnittstelle erfolgt über macOS. Der Adapter bestimmt keinen physischen Eingangsport.

## CoreMIDI

Im Quellbetrieb auf macOS mit Xcode Command Line Tools aus dem Repository ausführen.

```sh
swiftc -O backend/StageWatchMTC.swift -o .venv/StageWatchMTC
.venv/StageWatchMTC --selftest
```

Der Selbsttest arbeitet ohne MIDI-Verbindung. Alternativer Pfad über die Servervariable `STAGEWATCH_MTC_HELPER`. In der Prüfung „MIDI-Timecode“ Quellen auf dem **Server-Mac** laden und die bereits vorhandene QLab-Quelle per UID auswählen. Das [CoreMIDI](https://developer.apple.com/documentation/coremidi)-Hilfsprogramm öffnet nur einen Eingang für diese Quelle. MIDI-1.0-Gruppe 0, acht zusammenhängende Quarter Frames in Vorwärts- oder Rückwärtsreihenfolge und vollständige MTC-Full-Frame-SysEx-Meldungen. Bei Quellverlust wird ein Neustart frühestens 30 s nach dem letzten Start versucht. Bei fehlender Quelle oder fehlendem Helfer bleibt der Zustand unbekannt. Das MIDI-Routing bleibt unverändert.

## Vergleich, Fortschritt und Abnahme

1. Zwei **verschiedenen** Quellen derselben Timeline dieselbe frei gewählte Vergleichsgruppe geben. Ohne Gruppe nur Einzelanzeige. Die erste laufende Quelle ist Referenz, eine positive Abweichung bedeutet Vorsprung. Nur gleiche Bildrate, gleicher Drop-Modus, Empfangsabstand höchstens 200 ms und Vorwärtslauf erlauben den Vergleich.
2. Angezeigt wird der Rohwert. Für die Rechnung werden die [MTC Quarter Frames](https://www.rfc-editor.org/rfc/rfc6295.html#appendix-B.4.2) gemäß [MIDI-Spezifikation](https://educypedia.karadimov.info/library/The_MIDI_Specification.pdf#page=138) um zwei Frames in Laufrichtung korrigiert. Differenz in Frames abzüglich Empfangszeitversatz mal Bildrate. Systemzeit am StageWatch-Eingang, keine Hardware-Zeitstempel. Schwankende Netzlaufzeit, MIDI-Puffer, Abtastung und Uhrkorrekturen bleiben unkalibriert. Die Anzeige dient der Orientierung.
3. Zeitbereiche 01, 10 und 11 Stunden sowie Titelwechsel und Rücksprung prüfen. Negative Schritte oder mehr als vier zusätzliche Frames gegenüber dem erwarteten Fortschritt gelten als Sprung. Vergleiche pausieren danach mindestens 500 ms. Bei über 500 ms Paketabstand wird eine Lücke gezählt. Nach einer Sekunde ohne Werte ist der Empfang unterbrochen. Bei fortlaufend identischen Paketen ab 250 ms Stillstand, bei ausbleibenden Paketen kein nachgewiesener Stillstand.
4. Über „Timecode bei Bedarf“ und den Schalter „Timecode-Bedarf“ die Erwartung gezielt während der Show aktivieren. Vor geplanten Pausen ausschalten. Sprünge sind Hinweise, keine eigenen Alarme. Gegen einen Referenzmonitor prüfen. An der realen Hardware stehen Laufzeitmessung, Portkonflikte und Langzeittest noch aus.

Für die Überwachung von Prozess und USB-Gerät siehe [Agent](LIGHT_AGENT.md). Für den optionalen OSC-Export von grandMA3 siehe [separate Installation und Test](grandma3/README.md).

## Automatisch einrichten

Bei aktiver Produktion außerhalb der Show liest der manuelle Abgleich vorhandene Empfänger und beobachtet zusätzlich bis zu zwölf lokale CoreMIDI-Quellen sowie freie lokale IPv4-Adressen (maximal 16) für 2,5 Sekunden. Nur laufender, gültiger Timecode kommt für eine Zuordnung infrage. Bei genau einer passenden Quelle und einem zugehörigen Signalobjekt wird eine leere Konfiguration ergänzt. Vorhandene Zuordnungen bleiben erhalten. Die Erkennung verändert weder MIDI-Routen noch Zieladressen. Fremdbelegte UDP-Ports bleiben unberührt. Keine Art-Net-Pakete werden gesendet. Ohne laufende Wiedergabe zu einem geeigneten Zeitpunkt erneut prüfen.

Bei mehreren Treffern im Editor **Art-Net-Timecode suchen** oder **MIDI-Quellen laden** wählen. Quellen derselben Timeline erhalten nach Bestätigung dieselbe Vergleichsgruppe. Laufende Quellen werden unter **Monitoring → Licht und Timecode** automatisch verglichen, sofern Bildrate und zeitlicher Abstand passen.

## Status in der Geräteübersicht

Für ein Timecode-Signal mit genau einer MTC- oder ArtTimeCode-Prüfung liest StageWatch die bereits laufenden Empfänger bei jedem Planungsdurchlauf aus. Es werden keine weiteren Empfänger angelegt. Grün **Läuft** belegt gültigen Fortschritt der Quelle. Der Betriebszustand der sendenden Anwendung bleibt separat. Ein gültiger, wiederholt gleicher Wert erscheint gelb als **Stillstand**. Ein zuvor empfangenes Signal ohne gültige Pakete seit mindestens einer Sekunde erscheint bei aktiver Anforderung rot als **Signalverlust**, sonst grau als **Kein Empfang**. Vor dem ersten gültigen Messwert bleibt der Zustand unbekannt. Wartung und veraltete Messwerte haben Vorrang.

In der Karneval-Vorlage sind Aufbau und Abbau optional. In den übrigen Phasen gilt standardmäßig **Timecode-Bedarf**. Individuelle Erwartungen aus der Matrix haben Vorrang. Ein optionaler Stillstand löst keinen Störungseintrag aus. Bei aktiven Anforderungen gelten die Alarmstufe, Verzögerung, Schonzeit und Erholungszeit der jeweiligen Regel und Phase. Die Bewertung ist kein Nachweis der Synchronität beider Quellen.

## Licht-Mac

Licht-Agent 0.3.0 wertet den grandMA3 System Monitor ohne Lua aus. Für ältere Agenten kann die Desktop-App am Haupt-Mac mitlesen. [Einrichtung und Grenzen](LIGHT_AGENT.md)

MA-Net3 zeigt Showfile und Sessionverkehr am grandMA3-Agentengerät. Empfang über zwei Standardgruppen auf dem Haupt-Mac, ohne Lua. [Einrichtung](LIGHT_AGENT.md#ma-net3-auf-dem-haupt-mac)
