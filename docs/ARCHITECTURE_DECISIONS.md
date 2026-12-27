# Architekturentscheidungen ab 0.4

Die [Architektur](ARCHITEKTUR.md) mit einem FastAPI-Prozess bleibt bestehen. Neue Adapter teilen die Produktionsgrenze. Konfiguration, Monitorfreigabe und Auswahl im Browser sind getrennte Zustände. Bestandsproduktionen erhalten keine implizite Netzwerkfreigabe. Bei der Migration bleibt die Gerätekonfiguration erhalten.
