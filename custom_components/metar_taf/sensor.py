from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    DEGREE,
    UnitOfLength,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MetarTafCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MetarTafCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = []
    for icao in coordinator.stations:
        entities.extend(
            [
                RawMetarSensor(coordinator, icao),
                FlightCategorySensor(coordinator, icao),
                WindDirectionSensor(coordinator, icao),
                WindSpeedSensor(coordinator, icao),
                WindGustSensor(coordinator, icao),
                VisibilitySensor(coordinator, icao),
                CeilingSensor(coordinator, icao),
                TemperatureSensor(coordinator, icao),
                DewpointSensor(coordinator, icao),
                QnhSensor(coordinator, icao),
            ]
        )
    async_add_entities(entities)


class _Base(CoordinatorEntity[MetarTafCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: MetarTafCoordinator, icao: str, key: str) -> None:
        super().__init__(coordinator)
        self._icao = icao
        self._key = key
        self._attr_unique_id = f"{DOMAIN}_{icao.lower()}_{key}"

    @property
    def _station(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get(self._icao, {})

    @property
    def _metar(self) -> dict[str, Any]:
        return self._station.get("metar") or {}


class RawMetarSensor(_Base):
    """Primary entity used by the Lovelace card — full payload as attributes."""

    _attr_icon = "mdi:weather-cloudy-clock"

    def __init__(self, coordinator: MetarTafCoordinator, icao: str) -> None:
        super().__init__(coordinator, icao, "raw")
        self._attr_name = f"METAR {icao} raw"

    @property
    def native_value(self) -> str | None:
        return self._metar.get("raw") or None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        m = self._metar
        return {
            "icao": self._icao,
            "station_name": self._station.get("station_name"),
            "fetched_at": self._station.get("fetched_at"),
            "observed_at": m.get("observed_at"),
            "flight_category": m.get("flight_category"),
            "wind": m.get("wind"),
            "visibility_m": m.get("visibility_m"),
            "visibility_p6sm": m.get("visibility_p6sm"),
            "temperature_c": m.get("temperature_c"),
            "dewpoint_c": m.get("dewpoint_c"),
            "qnh_hpa": m.get("qnh_hpa"),
            "clouds": m.get("clouds"),
            "ceiling_ft": m.get("ceiling_ft"),
            "weather": m.get("weather"),
            "taf_raw": (self._station.get("taf") or {}).get("raw"),
            "taf_periods": (self._station.get("taf") or {}).get("periods"),
            "history": self._station.get("history"),
        }


class FlightCategorySensor(_Base):
    _attr_icon = "mdi:airplane"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "flight_category")
        self._attr_name = f"METAR {icao} flight category"

    @property
    def native_value(self):
        return self._metar.get("flight_category")


class WindDirectionSensor(_Base):
    _attr_native_unit_of_measurement = DEGREE
    _attr_icon = "mdi:compass-outline"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "wind_direction")
        self._attr_name = f"METAR {icao} wind direction"

    @property
    def native_value(self):
        return (self._metar.get("wind") or {}).get("direction")


class WindSpeedSensor(_Base):
    _attr_native_unit_of_measurement = UnitOfSpeed.KNOTS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:weather-windy"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "wind_speed")
        self._attr_name = f"METAR {icao} wind speed"

    @property
    def native_value(self):
        return (self._metar.get("wind") or {}).get("speed_kt")


class WindGustSensor(_Base):
    _attr_native_unit_of_measurement = UnitOfSpeed.KNOTS
    _attr_icon = "mdi:weather-windy-variant"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "wind_gust")
        self._attr_name = f"METAR {icao} wind gust"

    @property
    def native_value(self):
        return (self._metar.get("wind") or {}).get("gust_kt")


class VisibilitySensor(_Base):
    _attr_native_unit_of_measurement = UnitOfLength.METERS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:eye-outline"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "visibility")
        self._attr_name = f"METAR {icao} visibility"

    @property
    def native_value(self):
        return self._metar.get("visibility_m")


class CeilingSensor(_Base):
    _attr_native_unit_of_measurement = UnitOfLength.FEET
    _attr_icon = "mdi:cloud-outline"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "ceiling")
        self._attr_name = f"METAR {icao} ceiling"

    @property
    def native_value(self):
        return self._metar.get("ceiling_ft")


class TemperatureSensor(_Base):
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:thermometer"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "temperature")
        self._attr_name = f"METAR {icao} temperature"

    @property
    def native_value(self):
        return self._metar.get("temperature_c")


class DewpointSensor(_Base):
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_icon = "mdi:water-percent"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "dewpoint")
        self._attr_name = f"METAR {icao} dew point"

    @property
    def native_value(self):
        return self._metar.get("dewpoint_c")


class QnhSensor(_Base):
    _attr_native_unit_of_measurement = UnitOfPressure.HPA
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:gauge"

    def __init__(self, coordinator, icao):
        super().__init__(coordinator, icao, "qnh")
        self._attr_name = f"METAR {icao} QNH"

    @property
    def native_value(self):
        return self._metar.get("qnh_hpa")
