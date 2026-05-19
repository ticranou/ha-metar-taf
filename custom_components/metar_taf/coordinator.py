from __future__ import annotations

import logging
from collections import deque
from datetime import datetime, timezone
from typing import Any

import async_timeout
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    HISTORY_MAX_POINTS,
    METAR_URL,
    TAF_URL,
)
from .parser import parse_metar, parse_taf

_LOGGER = logging.getLogger(__name__)


class MetarTafCoordinator(DataUpdateCoordinator):
    """Fetches METAR + TAF for a list of ICAO stations on a fixed interval."""

    def __init__(self, hass: HomeAssistant, stations: list[str]) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}({','.join(stations)})",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.stations = stations
        self._history: dict[str, deque] = {s: deque(maxlen=HISTORY_MAX_POINTS) for s in stations}

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        session = async_get_clientsession(self.hass)
        ids = ",".join(self.stations)
        params_metar = {"ids": ids, "format": "json", "hours": 6}
        params_taf = {"ids": ids, "format": "json"}

        try:
            async with async_timeout.timeout(20):
                async with session.get(METAR_URL, params=params_metar) as r:
                    r.raise_for_status()
                    metar_rows = await r.json()
                async with session.get(TAF_URL, params=params_taf) as r:
                    r.raise_for_status()
                    taf_rows = await r.json()
        except Exception as exc:  # noqa: BLE001
            raise UpdateFailed(f"NOAA fetch failed: {exc}") from exc

        latest_metar: dict[str, dict[str, Any]] = {}
        for row in metar_rows or []:
            icao = (row.get("icaoId") or "").upper()
            if not icao:
                continue
            existing = latest_metar.get(icao)
            obs = row.get("obsTime", 0)
            if existing is None or obs > existing.get("obsTime", 0):
                latest_metar[icao] = row

        taf_by_icao: dict[str, str] = {}
        for row in taf_rows or []:
            icao = (row.get("icaoId") or "").upper()
            raw = row.get("rawTAF") or ""
            if icao and raw:
                taf_by_icao.setdefault(icao, raw)

        result: dict[str, dict[str, Any]] = {}
        for icao in self.stations:
            row = latest_metar.get(icao)
            raw_metar = (row or {}).get("rawOb", "")
            station_name = (row or {}).get("name", "")
            parsed = parse_metar(raw_metar) if raw_metar else {"raw": ""}
            taf = parse_taf(taf_by_icao.get(icao, ""))

            if parsed.get("observed_at"):
                self._push_history(icao, parsed)

            result[icao] = {
                "icao": icao,
                "station_name": station_name,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "metar": parsed,
                "taf": taf,
                "history": list(self._history[icao]),
            }
        return result

    def _push_history(self, icao: str, parsed: dict[str, Any]) -> None:
        entry = {
            "t": parsed.get("observed_at"),
            "temp": parsed.get("temperature_c"),
            "wind": (parsed.get("wind") or {}).get("speed_kt"),
            "gust": (parsed.get("wind") or {}).get("gust_kt"),
            "visi": parsed.get("visibility_m"),
            "qnh": parsed.get("qnh_hpa"),
            "ceiling": parsed.get("ceiling_ft"),
        }
        h = self._history[icao]
        if h and h[-1].get("t") == entry["t"]:
            return
        h.append(entry)
