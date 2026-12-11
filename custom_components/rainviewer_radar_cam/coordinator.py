"""DataUpdateCoordinator for RainViewer Radar Camera integration."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import io
import logging
import math
from pathlib import Path
from typing import Any

from aiohttp import ClientError, ClientTimeout
from PIL import Image, ImageDraw, ImageFont
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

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
    DOMAIN,
    FRAME_DURATION_MS,
    LAST_FRAME_DURATION_MS,
    MAP_STYLE,
    MARKER_LAT,
    MARKER_LON,
    RADAR_FRAME_COUNT,
    RAINVIEWER_API_URL,
    RAINVIEWER_TILE_PATH,
    SCAN_INTERVAL as DEFAULT_SCAN_INTERVAL,
    SHOW_MARKER,
    SHOW_TIMESTAMP,
    TILE_RADIUS,
    TILE_SIZE,
    USE_HA_LOCATION,
    USER_AGENT,
    ZOOM,
)

_LOGGER = logging.getLogger(__name__)


def _lat_lon_to_tile_xy(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    """Convert geographic coordinates (lat, lon) to fractional Web Mercator tile coordinates."""
    n = 2**zoom
    tx = (lon + 180.0) / 360.0 * n
    lat_clamped = max(-85.05112878, min(85.05112878, lat))
    lat_rad = math.radians(lat_clamped)
    ty = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    return tx, ty


class RainViewerRadarCoordinator(DataUpdateCoordinator[bytes | None]):
    """Coordinator to fetch RainViewer radar tiles and render an animated GIF."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the RainViewer Radar coordinator."""
        config: dict[str, Any] = {**entry.data, **entry.options}

        use_ha_location = bool(config.get(CONF_USE_HA_LOCATION, USE_HA_LOCATION))
        if use_ha_location:
            ha_lat = float(getattr(hass.config, "latitude", CENTER_LAT))
            ha_lon = float(getattr(hass.config, "longitude", CENTER_LON))
            self._center_lat = ha_lat
            self._center_lon = ha_lon
            self._marker_lat = ha_lat
            self._marker_lon = ha_lon
        else:
            self._center_lat = float(config.get(CONF_CENTER_LAT, CENTER_LAT))
            self._center_lon = float(config.get(CONF_CENTER_LON, CENTER_LON))
            self._marker_lat = float(config.get(CONF_MARKER_LAT, MARKER_LAT))
            self._marker_lon = float(config.get(CONF_MARKER_LON, MARKER_LON))

        self._zoom = int(config.get(CONF_ZOOM, ZOOM))
        self._map_style = str(config.get(CONF_MAP_STYLE, MAP_STYLE))
        self._show_marker = bool(config.get(CONF_SHOW_MARKER, SHOW_MARKER))
        self._show_timestamp = bool(
            config.get(CONF_SHOW_TIMESTAMP, SHOW_TIMESTAMP)
        )
        self._scan_interval = int(
            config.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )

        self._cache_dir = Path(hass.config.path(".storage", DOMAIN))
        self.last_updated: datetime | None = None

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(minutes=self._scan_interval),
        )

    async def _async_update_data(self) -> bytes | None:
        """Fetch latest radar frames and return animated GIF bytes."""
        try:
            gif_bytes = await self._async_render_radar_gif()
            if gif_bytes is not None:
                self.last_updated = dt_util.utcnow()
                return gif_bytes
        except Exception:
            _LOGGER.exception("Unexpected error updating RainViewer radar GIF")

        return self.data

    async def _async_fetch_bytes(self, url: str) -> bytes | None:
        """Download raw bytes from a URL."""
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    _LOGGER.debug("HTTP %s fetching %s", resp.status, url)
                    return None
                return await resp.read()
        except (ClientError, TimeoutError) as err:
            _LOGGER.debug("Request failed for %s: %s", url, err)
            return None

    async def _async_get_basemap(self, cx: int, cy: int) -> Image.Image:
        """Load the basemap from local PNG cache or download and cache it."""
        cache_path = (
            self._cache_dir
            / f"basemap_{self._map_style}_z{self._zoom}_x{cx}_y{cy}.png"
        )
        cached = await self.hass.async_add_executor_job(
            self._load_cached_png, cache_path
        )
        if cached is not None:
            return cached

        url_template = BASEMAP_URLS.get(self._map_style, BASEMAP_URLS[MAP_STYLE])
        grid_coords = [
            (dx, dy, cx + dx, cy + dy)
            for dy in range(-TILE_RADIUS, TILE_RADIUS + 1)
            for dx in range(-TILE_RADIUS, TILE_RADIUS + 1)
        ]
        n = 2**self._zoom
        tasks = [
            self._async_fetch_bytes(
                url_template.format(z=self._zoom, x=tx % n, y=ty)
            )
            if 0 <= ty < n
            else asyncio.sleep(0, result=None)
            for _, _, tx, ty in grid_coords
        ]
        tile_blobs = await asyncio.gather(*tasks)

        return await self.hass.async_add_executor_job(
            self._stitch_and_cache_basemap,
            grid_coords,
            tile_blobs,
            cache_path,
        )

    @staticmethod
    def _load_cached_png(path: Path) -> Image.Image | None:
        """Load a cached PNG image from disk if present."""
        if not path.is_file():
            return None
        try:
            with Image.open(path) as img:
                return img.convert("RGBA")
        except Exception:
            return None

    @staticmethod
    def _stitch_and_cache_basemap(
        grid_coords: list[tuple[int, int, int, int]],
        tile_blobs: list[bytes | None],
        cache_path: Path,
    ) -> Image.Image:
        """Stitch basemap tiles into a single RGBA image and save to cache."""
        grid_dim = TILE_RADIUS * 2 + 1
        canvas_size = grid_dim * TILE_SIZE
        canvas = Image.new("RGBA", (canvas_size, canvas_size), (24, 30, 40, 255))

        all_tiles_ok = True
        for (dx, dy, _, _), blob in zip(grid_coords, tile_blobs):
            if not blob:
                all_tiles_ok = False
                continue
            try:
                with Image.open(io.BytesIO(blob)) as tile:
                    px = (dx + TILE_RADIUS) * TILE_SIZE
                    py = (dy + TILE_RADIUS) * TILE_SIZE
                    canvas.paste(tile.convert("RGBA"), (px, py))
            except Exception:
                all_tiles_ok = False

        if all_tiles_ok:
            try:
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                canvas.save(cache_path, format="PNG")
            except OSError as err:
                _LOGGER.warning("Could not cache basemap to %s: %s", cache_path, err)

        return canvas

    async def _async_render_radar_gif(self) -> bytes | None:
        """Download RainViewer metadata and radar tiles, then encode animated GIF."""
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                RAINVIEWER_API_URL,
                headers={"User-Agent": USER_AGENT},
                timeout=ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    _LOGGER.warning("RainViewer API returned HTTP %s", resp.status)
                    return None
                metadata = await resp.json()
        except (ClientError, TimeoutError, ValueError) as err:
            _LOGGER.warning("Failed to fetch RainViewer metadata: %s", err)
            return None

        host = metadata.get("host", "https://tilecache.rainviewer.com")
        past_frames = metadata.get("radar", {}).get("past", [])[-RADAR_FRAME_COUNT:]
        if not past_frames:
            _LOGGER.warning("RainViewer API returned no past radar frames")
            return None

        center_tx, center_ty = _lat_lon_to_tile_xy(
            self._center_lat, self._center_lon, self._zoom
        )
        cx, cy = int(center_tx), int(center_ty)

        basemap = await self._async_get_basemap(cx, cy)

        n = 2**self._zoom
        grid_coords = [
            (dx, dy, cx + dx, cy + dy)
            for dy in range(-TILE_RADIUS, TILE_RADIUS + 1)
            for dx in range(-TILE_RADIUS, TILE_RADIUS + 1)
        ]

        async def _fetch_frame_tiles(frame_path: str) -> list[bytes | None]:
            tasks = [
                self._async_fetch_bytes(
                    f"{host}{frame_path}"
                    + RAINVIEWER_TILE_PATH.format(z=self._zoom, x=tx % n, y=ty)
                )
                if 0 <= ty < n
                else asyncio.sleep(0, result=None)
                for _, _, tx, ty in grid_coords
            ]
            return await asyncio.gather(*tasks)

        all_frame_blobs = await asyncio.gather(
            *[_fetch_frame_tiles(frame["path"]) for frame in past_frames]
        )

        marker_px: tuple[int, int] | None = None
        if self._show_marker:
            mx, my = _lat_lon_to_tile_xy(
                self._marker_lat, self._marker_lon, self._zoom
            )
            px = int((mx - (cx - TILE_RADIUS)) * TILE_SIZE)
            py = int((my - (cy - TILE_RADIUS)) * TILE_SIZE)
            if 0 <= px < basemap.width and 0 <= py < basemap.height:
                marker_px = (px, py)

        frame_labels: list[str] | None = None
        if self._show_timestamp:
            updated_local = dt_util.as_local(dt_util.utcnow()).strftime("%H:%M")
            frame_labels = []
            for frame in past_frames:
                ts = frame.get("time")
                if isinstance(ts, (int, float)):
                    frame_local = dt_util.as_local(
                        dt_util.utc_from_timestamp(ts)
                    ).strftime("%H:%M")
                    frame_labels.append(f"Radar {frame_local} · Stand {updated_local}")
                else:
                    frame_labels.append(f"Stand {updated_local}")

        return await self.hass.async_add_executor_job(
            self._build_gif,
            basemap,
            grid_coords,
            all_frame_blobs,
            marker_px,
            frame_labels,
        )

    @staticmethod
    def _load_badge_font() -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
        """Load a readable font for the timestamp badge."""
        try:
            return ImageFont.load_default(size=18)
        except TypeError:
            return ImageFont.load_default()

    @staticmethod
    def _build_gif(
        basemap: Image.Image,
        grid_coords: list[tuple[int, int, int, int]],
        all_frame_blobs: list[list[bytes | None]],
        marker_px: tuple[int, int] | None,
        frame_labels: list[str] | None = None,
    ) -> bytes:
        """Composite radar overlays onto basemap and encode animated GIF."""
        frames: list[Image.Image] = []
        font = RainViewerRadarCoordinator._load_badge_font() if frame_labels else None

        for idx, frame_blobs in enumerate(all_frame_blobs):
            overlay = Image.new("RGBA", basemap.size, (0, 0, 0, 0))
            for (dx, dy, _, _), blob in zip(grid_coords, frame_blobs):
                if not blob:
                    continue
                try:
                    with Image.open(io.BytesIO(blob)) as tile:
                        px = (dx + TILE_RADIUS) * TILE_SIZE
                        py = (dy + TILE_RADIUS) * TILE_SIZE
                        overlay.paste(tile.convert("RGBA"), (px, py))
                except Exception:
                    continue

            composite = Image.alpha_composite(basemap, overlay)

            if marker_px is not None:
                draw = ImageDraw.Draw(composite)
                mx, my = marker_px
                outer_r = 8
                inner_r = 5
                draw.ellipse(
                    (mx - outer_r, my - outer_r, mx + outer_r, my + outer_r),
                    fill=(255, 255, 255, 255),
                )
                draw.ellipse(
                    (mx - inner_r, my - inner_r, mx + inner_r, my + inner_r),
                    fill=(229, 57, 53, 255),
                )

            if frame_labels and font is not None and idx < len(frame_labels):
                label = frame_labels[idx]
                badge_layer = Image.new("RGBA", composite.size, (0, 0, 0, 0))
                badge_draw = ImageDraw.Draw(badge_layer)
                bbox = badge_draw.textbbox((0, 0), label, font=font)
                text_w = bbox[2] - bbox[0]
                text_h = bbox[3] - bbox[1]
                pad_x = 12
                pad_y = 7
                badge_w = text_w + pad_x * 2
                badge_h = text_h + pad_y * 2
                box_x0 = (composite.width - badge_w) // 2
                box_y0 = int(composite.height * 0.23)
                box_x1 = box_x0 + badge_w
                box_y1 = box_y0 + badge_h
                badge_draw.rounded_rectangle(
                    (box_x0, box_y0, box_x1, box_y1),
                    radius=8,
                    fill=(10, 15, 24, 185),
                )
                badge_draw.text(
                    (box_x0 + pad_x - bbox[0], box_y0 + pad_y - bbox[1]),
                    label,
                    font=font,
                    fill=(255, 255, 255, 255),
                )
                composite = Image.alpha_composite(composite, badge_layer)

            frames.append(
                composite.convert("P", palette=Image.Palette.ADAPTIVE, colors=256)
            )

        durations = [FRAME_DURATION_MS] * (len(frames) - 1) + [LAST_FRAME_DURATION_MS]
        output = io.BytesIO()
        frames[0].save(
            output,
            format="GIF",
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            optimize=True,
        )
        return output.getvalue()
