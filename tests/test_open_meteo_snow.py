"""Unit tests for the Open-Meteo Snow Forecast integration."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _install_ha_stubs() -> None:
    """Install lightweight Home Assistant / aiohttp stubs when HA is not installed."""
    if "aiohttp" not in sys.modules:
        aiohttp_mod = types.ModuleType("aiohttp")

        class ClientError(Exception):
            pass

        class ClientTimeout:
            def __init__(self, total: float | None = None) -> None:
                self.total = total

        aiohttp_mod.ClientError = ClientError
        aiohttp_mod.ClientTimeout = ClientTimeout
        sys.modules["aiohttp"] = aiohttp_mod

    if "homeassistant" in sys.modules:
        return

    def _pkg(name: str) -> types.ModuleType:
        mod = types.ModuleType(name)
        mod.__path__ = []
        sys.modules[name] = mod
        return mod

    _pkg("homeassistant")
    _pkg("homeassistant.config_entries")
    _pkg("homeassistant.const")
    _pkg("homeassistant.core")
    _pkg("homeassistant.exceptions")
    _pkg("homeassistant.helpers")
    _pkg("homeassistant.helpers.aiohttp_client")
    _pkg("homeassistant.helpers.device_registry")
    _pkg("homeassistant.helpers.entity_platform")
    _pkg("homeassistant.helpers.update_coordinator")
    _pkg("homeassistant.components")
    _pkg("homeassistant.components.sensor")
    _pkg("homeassistant.util")
    _pkg("homeassistant.util.dt")

    sys.modules["homeassistant.config_entries"].ConfigEntry = type(
        "ConfigEntry", (), {"__class_getitem__": classmethod(lambda cls, item: cls)}
    )

    const = sys.modules["homeassistant.const"]
    const.CONF_LATITUDE = "latitude"
    const.CONF_LONGITUDE = "longitude"

    class Platform:
        SENSOR = "sensor"

    class UnitOfLength:
        CENTIMETERS = "cm"
        METERS = "m"

    class UnitOfPrecipitationDepth:
        MILLIMETERS = "mm"

    class UnitOfSpeed:
        KILOMETERS_PER_HOUR = "km/h"

    class UnitOfTemperature:
        CELSIUS = "°C"

    const.Platform = Platform
    const.PERCENTAGE = "%"
    const.UnitOfLength = UnitOfLength
    const.UnitOfPrecipitationDepth = UnitOfPrecipitationDepth
    const.UnitOfSpeed = UnitOfSpeed
    const.UnitOfTemperature = UnitOfTemperature

    sys.modules["homeassistant.core"].HomeAssistant = object

    class HomeAssistantError(Exception):
        pass

    sys.modules["homeassistant.exceptions"].HomeAssistantError = HomeAssistantError
    sys.modules["homeassistant.helpers.aiohttp_client"].async_get_clientsession = (
        MagicMock()
    )

    class DeviceEntryType:
        SERVICE = "service"

    class DeviceInfo(dict):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)

    dev_reg = sys.modules["homeassistant.helpers.device_registry"]
    dev_reg.DeviceEntryType = DeviceEntryType
    dev_reg.DeviceInfo = DeviceInfo

    sys.modules["homeassistant.helpers.entity_platform"].AddEntitiesCallback = object

    class UpdateFailed(Exception):
        pass

    class DataUpdateCoordinator:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __class_getitem__(cls, item):
            return cls

    class CoordinatorEntity:
        def __init__(self, coordinator) -> None:
            self.coordinator = coordinator

        def __class_getitem__(cls, item):
            return cls

    uc = sys.modules["homeassistant.helpers.update_coordinator"]
    uc.DataUpdateCoordinator = DataUpdateCoordinator
    uc.CoordinatorEntity = CoordinatorEntity
    uc.UpdateFailed = UpdateFailed

    class SensorDeviceClass:
        PRECIPITATION = "precipitation"
        DISTANCE = "distance"
        TEMPERATURE = "temperature"
        WIND_SPEED = "wind_speed"

    class SensorStateClass:
        MEASUREMENT = "measurement"

    from dataclasses import dataclass

    @dataclass(frozen=True, kw_only=True)
    class SensorEntityDescription:
        key: str
        translation_key: str | None = None
        native_unit_of_measurement: str | None = None
        device_class: str | None = None
        state_class: str | None = None
        icon: str | None = None
        entity_registry_enabled_default: bool = True

    class SensorEntity:
        pass

    sensor_mod = sys.modules["homeassistant.components.sensor"]
    sensor_mod.SensorDeviceClass = SensorDeviceClass
    sensor_mod.SensorStateClass = SensorStateClass
    sensor_mod.SensorEntityDescription = SensorEntityDescription
    sensor_mod.SensorEntity = SensorEntity

    dt_mod = sys.modules["homeassistant.util.dt"]
    dt_mod.utcnow = lambda: datetime.now(timezone.utc)
    sys.modules["homeassistant.util"].dt = dt_mod


_install_ha_stubs()

import aiohttp  # noqa: E402
from custom_components.open_meteo_snow.coordinator import (  # noqa: E402
    CannotConnectError,
    async_fetch_snow_forecast,
)
from custom_components.open_meteo_snow.sensor import (  # noqa: E402
    SENSOR_DESCRIPTIONS,
    _get_current_hour_index,
    _get_current_snow_depth_cm,
    _get_daily_forecast_attributes,
    _get_daily_snowfall,
    _sum_next_hours,
)


def _sample_payload() -> dict:
    """Build a realistic 3-day Open-Meteo payload."""
    hours = [f"2026-12-09T{h:02d}:00" for h in range(24)] + [
        f"2026-12-10T{h:02d}:00" for h in range(24)
    ]
    snowfall = [0.0] * 10 + [0.5, 1.0, 0.5, 0.0, 0.0, 0.0] + [0.2] * 32
    snow_depth = [0.01] * 10 + [0.024] + [0.03] * 37
    return {
        "utc_offset_seconds": 3600,
        "hourly": {
            "time": hours,
            "snowfall": snowfall,
            "snow_depth": snow_depth,
            "freezing_level_height": [900.0] * 48,
            "temperature_2m": [-1.5] * 48,
            "apparent_temperature": [-5.2] * 48,
            "precipitation": [0.5] * 48,
            "precipitation_probability": [80] * 48,
            "weather_code": [73] * 48,
            "wind_speed_10m": [14.2] * 48,
            "wind_gusts_10m": [28.7] * 48,
        },
        "daily": {
            "time": ["2026-12-09", "2026-12-10", "2026-12-11"],
            "snowfall_sum": [3.5, 1.2, 0.0],
            "temperature_2m_max": [1.4, 2.0, 3.1],
            "temperature_2m_min": [-4.2, -3.5, -2.0],
        },
    }


class TestSensorCalculations(unittest.TestCase):
    """Test hourly/daily snow calculations and timezone matching."""

    def test_current_hour_index_matches_location_timezone(self) -> None:
        data = _sample_payload()
        # 09:30 UTC + 3600s = 10:30 local -> index 10 ("2026-12-09T10:00")
        with patch(
            "custom_components.open_meteo_snow.sensor.dt_util.utcnow",
            return_value=datetime(2026, 12, 9, 9, 30, tzinfo=timezone.utc),
        ):
            self.assertEqual(_get_current_hour_index(data), 10)
            self.assertEqual(_sum_next_hours(data, 6), 2.0)
            self.assertEqual(_sum_next_hours(data, 24), 5.6)
            self.assertEqual(_get_current_snow_depth_cm(data), 2.4)

    def test_current_hour_index_empty_times(self) -> None:
        self.assertIsNone(_get_current_hour_index({"hourly": {"time": []}}))

    def test_none_values_handled_gracefully(self) -> None:
        data = {
            "utc_offset_seconds": 0,
            "hourly": {
                "time": ["2026-12-09T10:00", "2026-12-09T11:00"],
                "snowfall": [None, None],
                "snow_depth": [None, 0.05],
            },
        }
        with patch(
            "custom_components.open_meteo_snow.sensor.dt_util.utcnow",
            return_value=datetime(2026, 12, 9, 10, 15, tzinfo=timezone.utc),
        ):
            self.assertIsNone(_sum_next_hours(data, 6))
            self.assertIsNone(_get_current_snow_depth_cm(data))

    def test_daily_snowfall_and_attributes(self) -> None:
        data = _sample_payload()
        self.assertEqual(_get_daily_snowfall(data, 0), 3.5)
        self.assertEqual(_get_daily_snowfall(data, 1), 1.2)
        self.assertIsNone(_get_daily_snowfall(data, 5))
        self.assertEqual(
            _get_daily_forecast_attributes(data),
            {"forecast": {"2026-12-09": 3.5, "2026-12-10": 1.2, "2026-12-11": 0.0}},
        )

    def test_extra_winter_sensor_descriptions(self) -> None:
        data = _sample_payload()
        by_key = {desc.key: desc for desc in SENSOR_DESCRIPTIONS}
        with patch(
            "custom_components.open_meteo_snow.sensor.dt_util.utcnow",
            return_value=datetime(2026, 12, 9, 9, 30, tzinfo=timezone.utc),
        ):
            self.assertEqual(by_key["freezing_level_height"].value_fn(data), 900.0)
            self.assertEqual(by_key["temperature"].value_fn(data), -1.5)
            self.assertEqual(by_key["apparent_temperature"].value_fn(data), -5.2)
            self.assertEqual(by_key["temperature_max_today"].value_fn(data), 1.4)
            self.assertEqual(by_key["temperature_min_today"].value_fn(data), -4.2)
            self.assertEqual(by_key["precipitation_next_24h"].value_fn(data), 12.0)
            self.assertEqual(by_key["precipitation_probability"].value_fn(data), 80)
            self.assertEqual(by_key["wind_speed"].value_fn(data), 14.2)
            self.assertEqual(by_key["wind_gusts"].value_fn(data), 28.7)
            self.assertEqual(by_key["weather_code"].value_fn(data), 73)

        core_keys = {
            "snowfall_today",
            "snowfall_tomorrow",
            "snowfall_next_6h",
            "snowfall_next_24h",
            "snow_depth",
        }
        for key, desc in by_key.items():
            self.assertEqual(desc.entity_registry_enabled_default, key in core_keys)


class TestCoordinatorApi(unittest.IsolatedAsyncioTestCase):
    """Test API fetch and error handling."""

    async def test_fetch_success(self) -> None:
        payload = _sample_payload()
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.json = AsyncMock(return_value=payload)
        mock_cm = MagicMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get.return_value = mock_cm

        with patch(
            "custom_components.open_meteo_snow.coordinator.async_get_clientsession",
            return_value=mock_session,
        ):
            result = await async_fetch_snow_forecast(MagicMock(), 48.1, 11.5)
        self.assertEqual(result, payload)
        sent_params = mock_session.get.call_args.kwargs["params"]
        self.assertEqual(sent_params["forecast_days"], 3)
        self.assertNotIn("elevation", sent_params)
        self.assertNotIn("models", sent_params)

    async def test_fetch_with_custom_options(self) -> None:
        payload = _sample_payload()
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.json = AsyncMock(return_value=payload)
        mock_cm = MagicMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get.return_value = mock_cm

        with patch(
            "custom_components.open_meteo_snow.coordinator.async_get_clientsession",
            return_value=mock_session,
        ):
            await async_fetch_snow_forecast(
                MagicMock(),
                47.3,
                11.4,
                forecast_days=10,
                elevation=1850,
                models="icon_d2",
            )
        sent_params = mock_session.get.call_args.kwargs["params"]
        self.assertEqual(sent_params["forecast_days"], 10)
        self.assertEqual(sent_params["elevation"], 1850)
        self.assertEqual(sent_params["models"], "icon_d2")

    async def test_fetch_http_error_raises(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 503
        mock_cm = MagicMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get.return_value = mock_cm

        with patch(
            "custom_components.open_meteo_snow.coordinator.async_get_clientsession",
            return_value=mock_session,
        ):
            with self.assertRaises(CannotConnectError):
                await async_fetch_snow_forecast(MagicMock(), 48.1, 11.5)

    async def test_fetch_invalid_payload_raises(self) -> None:
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.json = AsyncMock(return_value={"unexpected": True})
        mock_cm = MagicMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get.return_value = mock_cm

        with patch(
            "custom_components.open_meteo_snow.coordinator.async_get_clientsession",
            return_value=mock_session,
        ):
            with self.assertRaises(CannotConnectError):
                await async_fetch_snow_forecast(MagicMock(), 48.1, 11.5)

    async def test_fetch_client_error_raises(self) -> None:
        mock_session = MagicMock()
        mock_session.get.side_effect = aiohttp.ClientError("network down")

        with patch(
            "custom_components.open_meteo_snow.coordinator.async_get_clientsession",
            return_value=mock_session,
        ):
            with self.assertRaises(CannotConnectError):
                await async_fetch_snow_forecast(MagicMock(), 48.1, 11.5)


class TestMetadataAndTranslations(unittest.TestCase):
    """Test manifest, HACS config, and translation parity."""

    def test_manifest_keys_sorted(self) -> None:
        manifest = json.loads(
            (REPO_ROOT / "custom_components/open_meteo_snow/manifest.json").read_text()
        )
        keys = list(manifest.keys())
        self.assertEqual(keys[:2], ["domain", "name"])
        self.assertEqual(keys[2:], sorted(keys[2:]))

    def test_translations_match_strings(self) -> None:
        comp_dir = REPO_ROOT / "custom_components/open_meteo_snow"
        strings = json.loads((comp_dir / "strings.json").read_text())

        def collect_keys(obj: dict, prefix: str = "") -> list[str]:
            out: list[str] = []
            for k, v in obj.items():
                path = f"{prefix}.{k}" if prefix else k
                out.append(path)
                if isinstance(v, dict):
                    out.extend(collect_keys(v, path))
            return out

        expected = collect_keys(strings)
        for lang_file in ["translations/en.json", "translations/de.json"]:
            data = json.loads((comp_dir / lang_file).read_text())
            self.assertEqual(collect_keys(data), expected, lang_file)


if __name__ == "__main__":
    unittest.main()
