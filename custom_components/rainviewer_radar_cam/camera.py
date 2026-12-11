"""Camera platform for RainViewer Radar Camera."""

from __future__ import annotations

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_NAME, DOMAIN, FRAME_DURATION_MS
from .coordinator import RainViewerRadarCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RainViewer Radar Camera from a config entry."""
    coordinator: RainViewerRadarCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([RainViewerRadarCamera(coordinator, entry)])


class RainViewerRadarCamera(
    CoordinatorEntity[RainViewerRadarCoordinator], Camera
):
    """Representation of a RainViewer Radar camera entity."""

    content_type = "image/gif"
    frame_interval = FRAME_DURATION_MS / 1000.0

    def __init__(
        self,
        coordinator: RainViewerRadarCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the RainViewer Radar camera."""
        CoordinatorEntity.__init__(self, coordinator)
        Camera.__init__(self)
        config = {**entry.data, **entry.options}
        self._attr_unique_id = entry.entry_id
        self._attr_name = str(config.get(CONF_NAME, DEFAULT_NAME))

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the current animated radar GIF bytes."""
        return self.coordinator.data
