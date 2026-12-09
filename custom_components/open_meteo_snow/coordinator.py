"""DataUpdateCoordinator for Open-Meteo Snow Forecast."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    API_TIMEOUT_SECONDS,
    API_URL,
    CONF_ELEVATION,
    CONF_FORECAST_DAYS,
    CONF_MODELS,
    CONF_UPDATE_INTERVAL,
    DEFAULT_MODEL,
    DEFAULT_UPDATE_INTERVAL_MINUTES,
    DOMAIN,
    FORECAST_DAYS,
)

_LOGGER = logging.getLogger(__name__)


class CannotConnectError(HomeAssistantError):
    """Error to indicate we cannot connect to the Open-Meteo API."""


async def async_fetch_snow_forecast(
    hass: HomeAssistant,
    latitude: float,
    longitude: float,
    forecast_days: int = FORECAST_DAYS,
    elevation: int | float | None = None,
    models: str | None = None,
) -> dict[str, Any]:
    """Fetch snow forecast data from the Open-Meteo Forecast API."""
    session = async_get_clientsession(hass)
    params: dict[str, str | int | float] = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": (
            "snowfall,snow_depth,freezing_level_height,temperature_2m,"
            "apparent_temperature,precipitation,precipitation_probability,"
            "weather_code,wind_speed_10m,wind_gusts_10m"
        ),
        "daily": (
            "snowfall_sum,precipitation_sum,precipitation_probability_max,"
            "temperature_2m_max,temperature_2m_min,weather_code"
        ),
        "timezone": "auto",
        "forecast_days": forecast_days,
    }
    if elevation is not None:
        params["elevation"] = elevation
    if models and models != DEFAULT_MODEL:
        params["models"] = models
    timeout = aiohttp.ClientTimeout(total=API_TIMEOUT_SECONDS)

    try:
        async with session.get(API_URL, params=params, timeout=timeout) as response:
            if response.status != 200:
                raise CannotConnectError(
                    f"Open-Meteo API returned HTTP {response.status}"
                )
            data = await response.json()
    except (aiohttp.ClientError, TimeoutError) as err:
        raise CannotConnectError(f"Error communicating with Open-Meteo API: {err}") from err
    except ValueError as err:
        raise CannotConnectError(f"Invalid JSON received from Open-Meteo API: {err}") from err

    if not isinstance(data, dict) or "hourly" not in data or "daily" not in data:
        raise CannotConnectError("Unexpected response structure from Open-Meteo API")

    return data


class OpenMeteoSnowDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Class to manage fetching Open-Meteo snow forecast data."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.latitude: float = config_entry.options.get(
            CONF_LATITUDE, config_entry.data[CONF_LATITUDE]
        )
        self.longitude: float = config_entry.options.get(
            CONF_LONGITUDE, config_entry.data[CONF_LONGITUDE]
        )
        update_interval_minutes: int = config_entry.options.get(
            CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL_MINUTES
        )
        self.forecast_days: int = int(
            config_entry.options.get(CONF_FORECAST_DAYS, FORECAST_DAYS)
        )
        raw_elevation = config_entry.options.get(CONF_ELEVATION)
        self.elevation: int | None = (
            int(raw_elevation) if raw_elevation is not None else None
        )
        self.models: str = config_entry.options.get(CONF_MODELS, DEFAULT_MODEL)

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=update_interval_minutes),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch latest snow forecast data from Open-Meteo."""
        try:
            return await async_fetch_snow_forecast(
                self.hass,
                self.latitude,
                self.longitude,
                forecast_days=self.forecast_days,
                elevation=self.elevation,
                models=self.models,
            )
        except CannotConnectError as err:
            raise UpdateFailed(str(err)) from err
