"""Sensor platform for the Open-Meteo Snow Forecast integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import OpenMeteoSnowConfigEntry
from .const import DOMAIN
from .coordinator import OpenMeteoSnowDataUpdateCoordinator


def _get_current_hour_index(data: dict[str, Any]) -> int | None:
    """Find the index in hourly.time matching the location's current local hour."""
    times: list[str] = data.get("hourly", {}).get("time", [])
    if not times:
        return None

    utc_offset_seconds = int(data.get("utc_offset_seconds", 0))
    local_now = dt_util.utcnow().replace(tzinfo=None) + timedelta(
        seconds=utc_offset_seconds
    )
    local_hour = local_now.replace(minute=0, second=0, microsecond=0)
    target_str = local_hour.strftime("%Y-%m-%dT%H:00")

    if target_str in times:
        return times.index(target_str)

    for idx, time_str in enumerate(times):
        try:
            if datetime.fromisoformat(time_str) >= local_hour:
                return idx
        except ValueError:
            continue

    return len(times) - 1


def _get_daily_value(
    data: dict[str, Any],
    field: str,
    day_index: int,
    decimals: int = 2,
) -> float | None:
    """Return a daily numeric value for the given field and day index."""
    values: list[float | None] = data.get("daily", {}).get(field, [])
    if day_index >= len(values) or values[day_index] is None:
        return None
    return round(float(values[day_index]), decimals)


def _get_daily_snowfall(data: dict[str, Any], day_index: int) -> float | None:
    """Return daily snowfall sum in cm for the given day index."""
    return _get_daily_value(data, "snowfall_sum", day_index, decimals=2)


def _get_daily_forecast_attributes(data: dict[str, Any]) -> dict[str, Any]:
    """Return 3-day daily date-to-snowfall mapping as extra state attributes."""
    daily = data.get("daily", {})
    dates: list[str] = daily.get("time", [])
    sums: list[float | None] = daily.get("snowfall_sum", [])
    return {"forecast": dict(zip(dates, sums, strict=False))}


def _sum_next_hours(
    data: dict[str, Any],
    hours: int,
    field: str = "snowfall",
) -> float | None:
    """Sum hourly values for the next N hours from the current hour."""
    start_idx = _get_current_hour_index(data)
    if start_idx is None:
        return None

    values: list[float | None] = data.get("hourly", {}).get(field, [])
    window = [val for val in values[start_idx : start_idx + hours] if val is not None]
    if not window:
        return None
    return round(sum(window), 2)


def _get_current_hourly_value(
    data: dict[str, Any],
    field: str,
    scale: float = 1.0,
    decimals: int | None = 1,
) -> float | int | None:
    """Return current hour's value for an hourly field, optionally scaled."""
    idx = _get_current_hour_index(data)
    if idx is None:
        return None

    values: list[float | int | None] = data.get("hourly", {}).get(field, [])
    if idx >= len(values) or values[idx] is None:
        return None
    val = float(values[idx]) * scale
    if decimals is None:
        return int(round(val))
    return round(val, decimals)


def _get_current_snow_depth_cm(data: dict[str, Any]) -> float | None:
    """Return current hour snow depth converted from meters to cm."""
    val = _get_current_hourly_value(data, "snow_depth", scale=100.0, decimals=1)
    return float(val) if val is not None else None


@dataclass(frozen=True, kw_only=True)
class OpenMeteoSnowSensorEntityDescription(SensorEntityDescription):
    """Describe an Open-Meteo Snow Forecast sensor."""

    value_fn: Callable[[dict[str, Any]], float | int | None]
    attr_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


SENSOR_DESCRIPTIONS: tuple[OpenMeteoSnowSensorEntityDescription, ...] = (
    OpenMeteoSnowSensorEntityDescription(
        key="snowfall_today",
        translation_key="snowfall_today",
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-snowy-heavy",
        value_fn=lambda data: _get_daily_snowfall(data, 0),
        attr_fn=_get_daily_forecast_attributes,
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="snowfall_tomorrow",
        translation_key="snowfall_tomorrow",
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-snowy",
        value_fn=lambda data: _get_daily_snowfall(data, 1),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="snowfall_next_6h",
        translation_key="snowfall_next_6h",
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:snowflake",
        value_fn=lambda data: _sum_next_hours(data, 6),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="snowfall_next_24h",
        translation_key="snowfall_next_24h",
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:snowflake-alert",
        value_fn=lambda data: _sum_next_hours(data, 24),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="snow_depth",
        translation_key="snow_depth",
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:ruler",
        value_fn=_get_current_snow_depth_cm,
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="freezing_level_height",
        translation_key="freezing_level_height",
        native_unit_of_measurement=UnitOfLength.METERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer-chevron-down",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_current_hourly_value(
            data, "freezing_level_height", decimals=0
        ),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="temperature",
        translation_key="temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_current_hourly_value(data, "temperature_2m"),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="apparent_temperature",
        translation_key="apparent_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer-lines",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_current_hourly_value(data, "apparent_temperature"),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="temperature_max_today",
        translation_key="temperature_max_today",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer-high",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_daily_value(
            data, "temperature_2m_max", 0, decimals=1
        ),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="temperature_min_today",
        translation_key="temperature_min_today",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:thermometer-low",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_daily_value(
            data, "temperature_2m_min", 0, decimals=1
        ),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="precipitation_next_24h",
        translation_key="precipitation_next_24h",
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-rainy",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _sum_next_hours(data, 24, field="precipitation"),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="precipitation_probability",
        translation_key="precipitation_probability",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-partly-snowy-rainy",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_current_hourly_value(
            data, "precipitation_probability", decimals=None
        ),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="wind_speed",
        translation_key="wind_speed",
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        device_class=SensorDeviceClass.WIND_SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-windy",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_current_hourly_value(data, "wind_speed_10m"),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="wind_gusts",
        translation_key="wind_gusts",
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        device_class=SensorDeviceClass.WIND_SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:weather-windy-variant",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_current_hourly_value(data, "wind_gusts_10m"),
    ),
    OpenMeteoSnowSensorEntityDescription(
        key="weather_code",
        translation_key="weather_code",
        icon="mdi:weather-snowy-rainy",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _get_current_hourly_value(
            data, "weather_code", decimals=None
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OpenMeteoSnowConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Open-Meteo Snow Forecast sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        OpenMeteoSnowSensor(coordinator, entry, description)
        for description in SENSOR_DESCRIPTIONS
    )


class OpenMeteoSnowSensor(
    CoordinatorEntity[OpenMeteoSnowDataUpdateCoordinator], SensorEntity
):
    """Representation of an Open-Meteo Snow Forecast sensor."""

    entity_description: OpenMeteoSnowSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: OpenMeteoSnowDataUpdateCoordinator,
        entry: OpenMeteoSnowConfigEntry,
        description: OpenMeteoSnowSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
            manufacturer="Open-Meteo",
            model="Snow Forecast API",
        )

    @property
    def native_value(self) -> float | None:
        """Return the sensor value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return additional state attributes."""
        if (
            self.coordinator.data is None
            or self.entity_description.attr_fn is None
        ):
            return None
        return self.entity_description.attr_fn(self.coordinator.data)
