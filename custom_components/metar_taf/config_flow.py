from __future__ import annotations

import re

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_STATIONS, DOMAIN

ICAO_RE = re.compile(r"^[A-Z]{4}$")


class MetarTafConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            raw = user_input[CONF_STATIONS]
            codes = [c.strip().upper() for c in raw.split(",") if c.strip()]
            if not codes or not all(ICAO_RE.match(c) for c in codes):
                errors[CONF_STATIONS] = "invalid_icao"
            else:
                await self.async_set_unique_id(",".join(sorted(codes)))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"METAR/TAF ({', '.join(codes)})",
                    data={CONF_STATIONS: ",".join(codes)},
                )

        schema = vol.Schema({vol.Required(CONF_STATIONS, default="LFRM,LFRK,LFRD"): str})
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
