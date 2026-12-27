# Codex-Auftrag für Wiwaltill/ndi-multiview

Erweitere den nativen Mac-Host um eine freiwillige, separat widerrufbare Berechtigung zum lokalen Lesen der Senderdiagnose. Arbeite ausschließlich im Repository ndi-multiview. Beachte dessen lokale Entwicklungsregeln. Bestehende Fernbedienungen und deren Berechtigungen müssen unverändert funktionieren.

## Vertrag mit StageWatch

- Vorhandenes `GET http://127.0.0.1:53014/api/v1/status`, autorisiert mit eigenem Bearer-Token für Diagnosen. Nur auf Loopback. Dieses Token darf keine Konfiguration, Vorschaubilder, Archive, Authentisierungsdaten, Steuerung oder anderen Endpunkte freigeben. Niemals Token protokollieren oder in Backups aufnehmen.
- Gesonderte lokale Freigabe und Widerruf in den Einstellungen. Diagnose muss auch unabhängig vom LAN-Fernzugriff funktionieren. Das bisherige Protokoll v1 bleibt abwärtskompatibel.
- Oberste Ebene enthält `protocolVersion` 1, `instanceID` als pro Prozess eindeutige Zeichenkette und `runtime` mit folgenden Feldern.

| Feld im Objekt runtime | Bedeutung |
| --- | --- |
| running | Boolean, tatsächlicher NDI-Sender aktiv |
| frames | Anzahl abgeschlossener Aufrufe von mv_sender_send, nichtnegativer Integer |
| skipped | Anzahl übersprungener Sendeframes |
| sampledAt | UTC-Unixzeit in Sekunden der tatsächlichen Erfassung, Nachkommastellen zulässig |
| lastFrameAt | Gleiche Zeitbasis für letzten abgeschlossenen Sendeaufruf oder null |
| senderSource | Vollständiger Name aus mv_sender_source_name oder null |
| targetFps | Sollrate als Zahl oder null |
| ndiAvailable, error | Boolean und bereinigte Fehlermeldung ohne sensible Inhalte |
| sources | Bereits bekannte NDI-Quellnamen |
| inputStatus | Bestehende Empfänger mit source, connected, age in Sekunden, width, height. age ist null vor erstem Bild |

Nutze `NativeRemoteState.status()`, die Zähler von `OutputPerformance.currentCounters()` und die bestehende Sendeschleife. Keine zusätzlichen Receiver, Sender oder Vorschauframes erzeugen. Das Zählen und Zeitstempeln darf den Sendepfad nicht blockieren. Status höchstens einmal pro Sekunde neu bereitstellen, unabhängig von offenen Monitorfenstern. Bei ausgebliebener Aktualisierung darf sampledAt nicht fortgeschrieben werden. Der Abschluss des Aufrufs ist kein Empfangsnachweis.

## Tests und Dokumentation

Teste deaktivierte Diagnose, Widerruf, eingeschränkten Zugriff auf Status, fehlende Berechtigung bei anderen Endpunkten, Senderstart, Zählerfortschritt, Senderstillstand, fehlende Frames, Neustart und einen minimierten Editor. Dokumentiere Einrichtung und Widerruf unter macOS sowie den Umgang mit Schlüsseln. Lege die nicht vertraulichen Testsamples als Vertragstests ab und vergleiche mit `StageWatch/tests/test_video.py`. Keine Änderung produktiver Einstellungen oder Hardware.
