"""Constants for the Open-Meteo Snow Forecast integration."""

from __future__ import annotations

DOMAIN = "open_meteo_snow"

DEFAULT_NAME = "Snow Forecast"
DEFAULT_UPDATE_INTERVAL_MINUTES = 30
MIN_UPDATE_INTERVAL_MINUTES = 15
MAX_UPDATE_INTERVAL_MINUTES = 180

CONF_UPDATE_INTERVAL = "update_interval"
CONF_FORECAST_DAYS = "forecast_days"
CONF_ELEVATION = "elevation"
CONF_MODELS = "models"

API_URL = "https://api.open-meteo.com/v1/forecast"
API_TIMEOUT_SECONDS = 15
FORECAST_DAYS = 3
MIN_FORECAST_DAYS = 1
MAX_FORECAST_DAYS = 16

DEFAULT_MODEL = "best_match"
AVAILABLE_MODELS: list[str] = [
    "best_match",
    "icon_d2",
    "icon_eu",
    "icon_seamless",
    "ecmwf_ifs",
    "ecmwf_ifs025",
    "gfs_seamless",
    "meteofrance_seamless",
]
