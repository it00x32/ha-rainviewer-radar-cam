"""Config flow for RainViewer Radar Camera integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    BASEMAP_URLS,
    CENTER_LAT,
    CENTER_LON,
    CONF_CENTER_LAT,
    CONF_CENTER_LON,
    CONF_MAP_STYLE,
    CONF_MARKER_LAT,
    CONF_MARKER_LON,
    CONF_SCAN_INTERVAL,
    CONF_SHOW_MARKER,
    CONF_SHOW_TIMESTAMP,
    CONF_USE_HA_LOCATION,
    CONF_ZOOM,
    DEFAULT_NAME,
    DOMAIN,
    MAP_STYLE,
    MARKER_LAT,
    MARKER_LON,
    SCAN_INTERVAL,
    SHOW_MARKER,
    SHOW_TIMESTAMP,
    USE_HA_LOCATION,
    ZOOM,
)


def _build_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build the configuration schema with given defaults."""
    return vol.Schema(
        {
            vol.Required(
                CONF_NAME,
                default=defaults.get(CONF_NAME, DEFAULT_NAME),
            ): TextSelector(),
            vol.Required(
                CONF_USE_HA_LOCATION,
                default=defaults.get(CONF_USE_HA_LOCATION, USE_HA_LOCATION),
            ): BooleanSelector(),
            vol.Required(
                CONF_CENTER_LAT,
                default=defaults.get(CONF_CENTER_LAT, CENTER_LAT),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=-90,
                    max=90,
                    step="any",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_CENTER_LON,
                default=defaults.get(CONF_CENTER_LON, CENTER_LON),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=-180,
                    max=180,
                    step="any",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_MARKER_LAT,
                default=defaults.get(CONF_MARKER_LAT, MARKER_LAT),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=-90,
                    max=90,
                    step="any",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_MARKER_LON,
                default=defaults.get(CONF_MARKER_LON, MARKER_LON),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=-180,
                    max=180,
                    step="any",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_ZOOM,
                default=defaults.get(CONF_ZOOM, ZOOM),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=4,
                    max=7,
                    step=1,
                    mode=NumberSelectorMode.SLIDER,
                )
            ),
            vol.Required(
                CONF_MAP_STYLE,
                default=defaults.get(CONF_MAP_STYLE, MAP_STYLE),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=list(BASEMAP_URLS.keys()),
                    translation_key="map_style",
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_SHOW_MARKER,
                default=defaults.get(CONF_SHOW_MARKER, SHOW_MARKER),
            ): BooleanSelector(),
            vol.Required(
                CONF_SHOW_TIMESTAMP,
                default=defaults.get(CONF_SHOW_TIMESTAMP, SHOW_TIMESTAMP),
            ): BooleanSelector(),
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=defaults.get(CONF_SCAN_INTERVAL, SCAN_INTERVAL),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=2,
                    max=30,
                    step=1,
                    unit_of_measurement="min",
                    mode=NumberSelectorMode.SLIDER,
                )
            ),
        }
    )


class RainViewerRadarConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for RainViewer Radar Camera."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> RainViewerRadarOptionsFlow:
        """Return the options flow."""
        return RainViewerRadarOptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is not None:
            return self.async_create_entry(
                title=str(user_input[CONF_NAME]),
                data=user_input,
            )

        ha_lat = getattr(self.hass.config, "latitude", CENTER_LAT)
        ha_lon = getattr(self.hass.config, "longitude", CENTER_LON)
        defaults = {
            CONF_CENTER_LAT: ha_lat,
            CONF_CENTER_LON: ha_lon,
            CONF_MARKER_LAT: ha_lat,
            CONF_MARKER_LON: ha_lon,
        }
        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(defaults),
        )


class RainViewerRadarOptionsFlow(OptionsFlow):
    """Handle options flow for RainViewer Radar Camera."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self._config_entry.data, **self._config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(current),
        )
