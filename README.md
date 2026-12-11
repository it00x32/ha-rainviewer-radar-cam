<p align="center">
  <img src="custom_components/rainviewer_radar_cam/brand/logo.png" alt="RainViewer Radar Camera Logo" width="160" />
</p>

# RainViewer Radar Camera for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)

Eine benutzerdefinierte Home-Assistant-Integration, die eine animierte `camera.*`-Entität aus aktuellen [RainViewer](https://www.rainviewer.com/)-Wetterradar-Tiles und wählbaren Hintergrundkarten erzeugt.

A custom Home Assistant integration that provides an animated `camera.*` entity rendered from live [RainViewer](https://www.rainviewer.com/) weather radar tiles over selectable basemaps.

---

## Features / Funktionen

- **Animierte `camera.*`- & `image.*`-Entität**: Erzeugt periodisch ein animiertes GIF aus den letzten 10 RainViewer-`past`-Radarframes (Universal-Blue-Farbschema) inklusive 1200 ms Pause am Ende der Schleife und stellt es sowohl als `camera.*`- als auch als native `image.*`-Entität (`* GIF`) bereit.
- **Wählbare Hintergrundkarte**: Unterstützung für **Satellit** (Esri World Imagery), **OpenStreetMap** (OSM) und **Topografische Karte** (Esri World Topo) mit lokalem PNG-Caching in `.storage/rainviewer_radar_cam`.
- **Konfigurierbare Koordinaten & Marker**: Zentrum-Koordinaten, Zoomstufe (4–7), optionaler roter Home-Marker mit weißem Rand an eigenen Marker-Koordinaten sowie Scan-Intervall (2–30 Minuten) vollständig über die Home-Assistant-UI (Config Flow & Options Flow) konfigurierbar.

---

## Installation über HACS (Custom Repository)

1. **Custom Repository hinzufügen**: Öffne in Home Assistant **HACS → Integrationen**, klicke oben rechts auf das **⋮**-Menü → **Benutzerdefinierte Repositories**, füge die URL `https://github.com/it00x32/ha-rainviewer-radar-cam` als Kategorie **Integration** hinzu und klicke auf **Hinzufügen**.
2. **Integration installieren**: Suche in HACS nach **RainViewer Radar Camera**, lade die Integration herunter und starte Home Assistant neu.
3. **Einrichten**: Gehe zu **Einstellungen → Geräte & Dienste → Integration hinzufügen**, suche nach **RainViewer Radar Camera** und konfiguriere Standort, Kartenstil, Marker und Aktualisierungsintervall.
