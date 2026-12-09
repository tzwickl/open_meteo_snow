"""Constants for the Open-Meteo Snow Forecast integration."""

from __future__ import annotations

DOMAIN = "open_meteo_snow"

DEFAULT_NAME = "Snow Forecast"
DEFAULT_UPDATE_INTERVAL_MINUTES = 30
MIN_UPDATE_INTERVAL_MINUTES = 15
MAX_UPDATE_INTERVAL_MINUTES = 180

CONF_UPDATE_INTERVAL = "update_interval"

API_URL = "https://api.open-meteo.com/v1/forecast"
API_TIMEOUT_SECONDS = 15
FORECAST_DAYS = 3
