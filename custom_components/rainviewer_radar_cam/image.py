"""Image platform for RainViewer Radar Camera (native animated GIF entity)."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_NAME, DOMAIN
from .coordinator import RainViewerRadarCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RainViewer Radar animated GIF image entity from a config entry."""
    coordinator: RainViewerRadarCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([RainViewerRadarImage(hass, coordinator, entry)])


class RainViewerRadarImage(
    CoordinatorEntity[RainViewerRadarCoordinator], ImageEntity
):
    """Representation of a RainViewer Radar animated GIF image entity."""

    _attr_content_type = "image/gif"
    content_type = "image/gif"

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: RainViewerRadarCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the RainViewer Radar image entity."""
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, hass)
        config = {**entry.data, **entry.options}
        base_name = str(config.get(CONF_NAME, DEFAULT_NAME))
        self._attr_unique_id = f"{entry.entry_id}_image"
        self._attr_name = f"{base_name} GIF"
        self._attr_image_last_updated = coordinator.last_updated

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated GIF data from the coordinator."""
        self._attr_image_last_updated = self.coordinator.last_updated
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        """Return the animated radar GIF bytes."""
        return self.coordinator.data
