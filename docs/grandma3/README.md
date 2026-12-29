# Optionaler grandMA3-Statussender

Zielumgebung ist grandMA3 onPC 2.5.1.1 auf einem separaten Mac. Keine automatische Installation. Das [Ein-Datei-Plugin](StageWatch.xml) mit eingebettetem [Lua-Quelltext](StageWatch.lua) ist für eine kontrollierte Prüfung an einer Testshow vorgesehen. Die Freigabe für diese konkrete Version steht aus.

## Vorbereitung und Installation

1. In StageWatch die Prüfung „grandMA3 OSC“ mit der IPv4 des onPC-Macs sowie lokaler StageWatch-IPv4 und eigenem freien UDP-Port aktivieren. Nur im vertrauenswürdigen, isolierten Veranstaltungsnetz verwenden. Die Quell-IP ist kein Echtheitsnachweis.
2. Am Lichtsystem einen ausschließlich für diesen Export vorgesehenen [OSC-Ausgang](https://help.malighting.com/grandMA3/2.5/HTML/remote_inputs_osc.html) auf diese Ziel-IP und diesen Port ohne Prefix auswählen. OSC-Eingang ist für StageWatch entbehrlich. Keine vorhandene Steuerverbindung umwidmen. Die XML verwendet Ausgang 1. Bei anderer Nummer vor dem Start im Komponenten-Editor `local output = 1` anpassen.
3. Nur `StageWatch.xml` nach `gma3_library/datapools/plugins` kopieren. In einer Testshow einen leeren Platz im Plugin Pool bearbeiten, **Import** wählen, Laufwerk und XML wählen, importieren und den Editor schließen. Keine separate Lua-Datei erforderlich.
4. Plugin einmal manuell starten. Ein [Timer](https://help.malighting.com/grandMA3/2.2/HTML/lua_objectfree_timer.html) versendet maximal eine Stunde lang jede Sekunde den Status. Für einen vorzeitigen Abbruch nur diesen dedizierten Ausgang abschalten. Vor erneutem Start den Ablauf abwarten, um parallele Timer zu vermeiden.

## Prüfung

Die einzige ausgehende Nachricht ist `/stagewatch/ma3` mit einem OSC-String aus Sequenzname, Trennzeichen `|` und Cue-Name. Der Sender liest die [selektierte Sequenz](https://help.malighting.com/grandMA3/2.5/HTML/lua_objectfree_selectedsequence.html) und [deren zuletzt aktivierte Cue](https://help.malighting.com/grandMA3/2.1/HTML/lua_objectfree_getcurrentcue.html). Namen werden für den Aufruf von SendOSC auf 60 Zeichen begrenzt und Sonderzeichen ersetzt. Der Timer ändert keine Showparameter.

- Den Eingang mit der Anzeige der Testshow vergleichen. Fehlende Namen müssen leer bleiben. Bei fehlender API steht kein belastbarer Status zur Verfügung.
- Export am dedizierten Ausgang aussetzen und nach mindestens drei Sekunden plus Prüfrunde die fehlende Aktualität prüfen. Wiederaufnahme und Beenden der Produktion testen.
- Session, Timecode-Slot, empfangener Konsolen-Timecode, Parameterfreigabe und DMX-Key sind mit diesem Export unbelegt. Ein Heartbeat belegt ausschließlich den Empfang der Statusmeldung. Er erlaubt keine Aussage zur DMX-Ausgabe.
