"""Config flow for the Open-Meteo Snow Forecast integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    AVAILABLE_MODELS,
    CONF_ELEVATION,
    CONF_FORECAST_DAYS,
    CONF_MODELS,
    CONF_UPDATE_INTERVAL,
    DEFAULT_MODEL,
    DEFAULT_NAME,
    DEFAULT_UPDATE_INTERVAL_MINUTES,
    DOMAIN,
    FORECAST_DAYS,
    MAX_FORECAST_DAYS,
    MAX_UPDATE_INTERVAL_MINUTES,
    MIN_FORECAST_DAYS,
    MIN_UPDATE_INTERVAL_MINUTES,
)
from .coordinator import CannotConnectError, async_fetch_snow_forecast

_LOGGER = logging.getLogger(__name__)


def _build_location_schema(
    latitude: float,
    longitude: float,
) -> dict[Any, Any]:
    """Build shared map location picker schema field."""
    return {
        vol.Required(
            CONF_LOCATION,
            default={
                CONF_LATITUDE: latitude,
                CONF_LONGITUDE: longitude,
            },
        ): selector.LocationSelector(
            selector.LocationSelectorConfig(radius=False)
        ),
    }


class OpenMeteoSnowConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Open-Meteo Snow Forecast."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OpenMeteoSnowOptionsFlow:
        """Return the options flow handler."""
        return OpenMeteoSnowOptionsFlow(config_entry)

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        default_name = self.hass.config.location_name or DEFAULT_NAME

        if user_input is not None:
            location = user_input[CONF_LOCATION]
            latitude = float(location[CONF_LATITUDE])
            longitude = float(location[CONF_LONGITUDE])
            name = (user_input.get(CONF_NAME) or default_name).strip() or default_name

            unique_id = f"{round(latitude, 4)}_{round(longitude, 4)}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            try:
                await async_fetch_snow_forecast(self.hass, latitude, longitude)
            except CannotConnectError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error validating Open-Meteo Snow Forecast")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_NAME: name,
                        CONF_LATITUDE: latitude,
                        CONF_LONGITUDE: longitude,
                    },
                )

        schema = vol.Schema(
            {
                vol.Optional(CONF_NAME, default=default_name): str,
                **_build_location_schema(
                    self.hass.config.latitude,
                    self.hass.config.longitude,
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class OpenMeteoSnowOptionsFlow(OptionsFlow):
    """Handle options flow for Open-Meteo Snow Forecast."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}

        if user_input is not None:
            location = user_input[CONF_LOCATION]
            latitude = float(location[CONF_LATITUDE])
            longitude = float(location[CONF_LONGITUDE])
            update_interval = int(user_input[CONF_UPDATE_INTERVAL])
            forecast_days = int(user_input[CONF_FORECAST_DAYS])
            raw_elevation = user_input.get(CONF_ELEVATION)
            elevation = int(raw_elevation) if raw_elevation is not None else None
            models = user_input.get(CONF_MODELS, DEFAULT_MODEL)

            try:
                await async_fetch_snow_forecast(
                    self.hass,
                    latitude,
                    longitude,
                    forecast_days=forecast_days,
                    elevation=elevation,
                    models=models,
                )
            except CannotConnectError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error updating Open-Meteo Snow Forecast options")
                errors["base"] = "unknown"
            else:
                options_data: dict[str, Any] = {
                    CONF_LATITUDE: latitude,
                    CONF_LONGITUDE: longitude,
                    CONF_UPDATE_INTERVAL: update_interval,
                    CONF_FORECAST_DAYS: forecast_days,
                    CONF_MODELS: models,
                }
                if elevation is not None:
                    options_data[CONF_ELEVATION] = elevation
                return self.async_create_entry(title="", data=options_data)

        current_lat = self._config_entry.options.get(
            CONF_LATITUDE,
            self._config_entry.data[CONF_LATITUDE],
        )
        current_lon = self._config_entry.options.get(
            CONF_LONGITUDE,
            self._config_entry.data[CONF_LONGITUDE],
        )
        current_interval = self._config_entry.options.get(
            CONF_UPDATE_INTERVAL,
            DEFAULT_UPDATE_INTERVAL_MINUTES,
        )
        current_forecast_days = self._config_entry.options.get(
            CONF_FORECAST_DAYS,
            FORECAST_DAYS,
        )
        current_elevation = self._config_entry.options.get(CONF_ELEVATION)
        current_models = self._config_entry.options.get(CONF_MODELS, DEFAULT_MODEL)

        elevation_key = (
            vol.Optional(
                CONF_ELEVATION,
                description={"suggested_value": current_elevation},
            )
            if current_elevation is not None
            else vol.Optional(CONF_ELEVATION)
        )

        schema = vol.Schema(
            {
                **_build_location_schema(current_lat, current_lon),
                vol.Required(
                    CONF_UPDATE_INTERVAL,
                    default=current_interval,
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=MIN_UPDATE_INTERVAL_MINUTES,
                        max=MAX_UPDATE_INTERVAL_MINUTES,
                        step=1,
                        unit_of_measurement="min",
                        mode=selector.NumberSelectorMode.SLIDER,
                    )
                ),
                vol.Required(
                    CONF_FORECAST_DAYS,
                    default=current_forecast_days,
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=MIN_FORECAST_DAYS,
                        max=MAX_FORECAST_DAYS,
                        step=1,
                        unit_of_measurement="d",
                        mode=selector.NumberSelectorMode.SLIDER,
                    )
                ),
                elevation_key: selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=-500,
                        max=9000,
                        step=1,
                        unit_of_measurement="m",
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_MODELS,
                    default=current_models,
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=AVAILABLE_MODELS,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                        translation_key="models",
                    )
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
