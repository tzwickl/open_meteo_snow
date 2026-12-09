# <img src="https://raw.githubusercontent.com/tzwickl/open_meteo_snow/main/custom_components/open_meteo_snow/brand/icon.png" height="48" align="absmiddle"> Open-Meteo Snow Forecast

[![Validate](https://github.com/tzwickl/open_meteo_snow/actions/workflows/validate.yml/badge.svg)](https://github.com/tzwickl/open_meteo_snow/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tzwickl/open_meteo_snow)](https://github.com/tzwickl/open_meteo_snow/releases)

A Home Assistant custom integration that fetches hourly and daily snow forecast data from the free, keyless [Open-Meteo Forecast API](https://open-meteo.com/).

## Features

- **No API key required** — uses the public Open-Meteo Forecast API (`cloud_polling`).
- **Interactive map picker & defaults** — pre-fills your configured Home Assistant location name and coordinates (`latitude` / `longitude`) with an interactive map picker.
- **Options flow** — adjust location, polling interval (`15–180` minutes, default `30` min), forecast days (`1–16`), optional custom elevation (`m`), and weather model (`best_match`, `icon_d2`, `icon_eu`, `ecmwf_ifs`, `gfs_seamless`, etc.) from the UI.
- **Hourly & daily snow & winter metrics** — 5 core snow sensors enabled by default plus 10 optional winter weather sensors (disabled by default).
- **Translations** — includes English (`en`) and German (`de`).

## Entities

All sensors are grouped under a single **Open-Meteo** service device per configured location.

| Entity | Key | Unit | Device Class | Description |
| --- | --- | --- | --- | --- |
| **Expected Snowfall Today** | `snowfall_today` | `cm` | `precipitation` | Total expected snowfall today (`daily.snowfall_sum[0]`). Includes a `forecast` attribute mapping the next 3 days to snowfall. |
| **Expected Snowfall Tomorrow** | `snowfall_tomorrow` | `cm` | `precipitation` | Total expected snowfall tomorrow (`daily.snowfall_sum[1]`). |
| **Expected Snowfall Next 6h** | `snowfall_next_6h` | `cm` | `precipitation` | Sum of hourly snowfall over the next 6 hours starting from the current local hour. |
| **Expected Snowfall Next 24h** | `snowfall_next_24h` | `cm` | `precipitation` | Sum of hourly snowfall over the next 24 hours starting from the current local hour. |
| **Current Snow Depth** | `snow_depth` | `cm` | `distance` | Current hour's snow depth converted from meters to centimeters. |

### Optional Sensors (Disabled by Default)

Enable any of these in **Settings → Devices & services → Open-Meteo Snow Forecast → Entities**:

| Entity | Key | Unit | Device Class | Description |
| --- | --- | --- | --- | --- |
| **Freezing Level Height** | `freezing_level_height` | `m` | `distance` | Current hour's 0 °C altitude. |
| **Temperature** | `temperature` | `°C` | `temperature` | Current hour's 2 m air temperature. |
| **Feels Like Temperature** | `apparent_temperature` | `°C` | `temperature` | Current hour's apparent temperature. |
| **Max Temperature Today** | `temperature_max_today` | `°C` | `temperature` | Forecasted daily maximum temperature today. |
| **Min Temperature Today** | `temperature_min_today` | `°C` | `temperature` | Forecasted daily minimum temperature today. |
| **Expected Precipitation Next 24h** | `precipitation_next_24h` | `mm` | `precipitation` | Sum of total precipitation over the next 24 hours. |
| **Precipitation Probability** | `precipitation_probability` | `%` | — | Current hour's precipitation probability. |
| **Wind Speed** | `wind_speed` | `km/h` | `wind_speed` | Current hour's 10 m wind speed. |
| **Wind Gusts** | `wind_gusts` | `km/h` | `wind_speed` | Current hour's 10 m wind gusts. |
| **Weather Code** | `weather_code` | — | — | Current hour's WMO weather code. |

## Installation

### Option 1: HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tzwickl&repository=open_meteo_snow&category=integration)

1. Open **HACS** in Home Assistant → **Integrations** → three-dots menu → **Custom repositories**.
2. Add `https://github.com/tzwickl/open_meteo_snow` with category **Integration**.
3. Search for **Open-Meteo Snow Forecast** and click **Download**.
4. Restart Home Assistant.

### Option 2: Manual Installation

1. Copy or symlink `custom_components/open_meteo_snow` into your Home Assistant `config/custom_components/` directory:

   ```bash
   # Symlink (recommended for local development)
   mkdir -p /home/homeassistant/.homeassistant/custom_components
   ln -sfn /home/tzwickl/documents/projects/controllers/home_assistant/custom_components_repos/open_meteo_snow/custom_components/open_meteo_snow /home/homeassistant/.homeassistant/custom_components/open_meteo_snow
   ```

   Or copy directly:

   ```bash
   mkdir -p /home/homeassistant/.homeassistant/custom_components
   cp -r /home/tzwickl/documents/projects/controllers/home_assistant/custom_components_repos/open_meteo_snow/custom_components/open_meteo_snow /home/homeassistant/.homeassistant/custom_components/
   ```

2. Restart Home Assistant.

## Configuration

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=open_meteo_snow)

Go to **Settings → Devices & services → Add integration**, search for **Open-Meteo Snow Forecast**, pick your location on the map, and submit.

## License

MIT — see [LICENSE](LICENSE).
