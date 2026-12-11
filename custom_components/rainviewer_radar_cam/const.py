"""Constants for the RainViewer Radar Camera integration."""

from __future__ import annotations

DOMAIN = "rainviewer_radar_cam"

DEFAULT_NAME = "RainViewer Radar"
CENTER_LAT = 51.1657
CENTER_LON = 10.4515
MARKER_LAT = 51.1657
MARKER_LON = 10.4515
ZOOM = 7
MAP_STYLE = "satellite"
SCAN_INTERVAL = 5
SHOW_MARKER = True
SHOW_TIMESTAMP = True
USE_HA_LOCATION = True

CONF_USE_HA_LOCATION = "use_ha_location"
CONF_CENTER_LAT = "center_lat"
CONF_CENTER_LON = "center_lon"
CONF_MARKER_LAT = "marker_lat"
CONF_MARKER_LON = "marker_lon"
CONF_ZOOM = "zoom"
CONF_MAP_STYLE = "map_style"
CONF_SHOW_MARKER = "show_marker"
CONF_SHOW_TIMESTAMP = "show_timestamp"
CONF_SCAN_INTERVAL = "scan_interval"

BASEMAP_URLS: dict[str, str] = {
    "satellite": (
        "https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{y}/{x}"
    ),
    "osm": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "topo": (
        "https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Topo_Map/MapServer/tile/{z}/{y}/{x}"
    ),
}

RAINVIEWER_API_URL = "https://api.rainviewer.com/public/weather-maps.json"
RAINVIEWER_TILE_PATH = "/256/{z}/{x}/{y}/2/1_1.png"

RADAR_FRAME_COUNT = 10
FRAME_DURATION_MS = 500
LAST_FRAME_DURATION_MS = 1200

TILE_SIZE = 256
TILE_RADIUS = 1

USER_AGENT = "HomeAssistant-RainViewerRadarCam/1.0"
