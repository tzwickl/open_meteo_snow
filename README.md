# Open-Meteo Snow Forecast

[![Validate](https://github.com/tzwickl/open_meteo_snow/actions/workflows/validate.yml/badge.svg)](https://github.com/tzwickl/open_meteo_snow/actions/workflows/validate.yml)

A Home Assistant custom integration that fetches hourly and daily snow forecast data from the free, keyless [Open-Meteo Forecast API](https://open-meteo.com/).

## Features

- **No API key required** — uses the public Open-Meteo Forecast API.
- **UI configuration & options flow** — pre-fills your Home Assistant latitude and longitude, validates connectivity during setup, and lets you adjust coordinates and polling interval (15–180 minutes) from the UI.
- **Hourly & daily snow metrics** — tracks snowfall for today, tomorrow, the next 6 hours, the next 24 hours, and current snow depth.

## Entities

All sensors are grouped under a single **Open-Meteo** service device per configured location.

| Entity | Key | Unit | Device Class | Description |
| --- | --- | --- | --- | --- |
| **Expected Snowfall Today** | `snowfall_today` | `cm` | `precipitation` | Total expected snowfall today (`daily.snowfall_sum[0]`). Includes a `forecast` attribute mapping the next 3 days to snowfall. |
| **Expected Snowfall Tomorrow** | `snowfall_tomorrow` | `cm` | `precipitation` | Total expected snowfall tomorrow (`daily.snowfall_sum[1]`). |
| **Expected Snowfall Next 6h** | `snowfall_next_6h` | `cm` | `precipitation` | Sum of hourly snowfall over the next 6 hours starting from the current local hour. |
| **Expected Snowfall Next 24h** | `snowfall_next_24h` | `cm` | `precipitation` | Sum of hourly snowfall over the next 24 hours starting from the current local hour. |
| **Current Snow Depth** | `snow_depth` | `cm` | `distance` | Current hour's snow depth converted from meters to centimeters. |

## Installation

### Option 1: HACS Custom Repository

1. Open **HACS** in Home Assistant.
2. Click the three-dots menu in the top right and select **Custom repositories**.
3. Add the repository URL `https://github.com/tzwickl/open_meteo_snow` with category **Integration**.
4. Search for **Open-Meteo Snow Forecast** and click **Download**.
5. Restart Home Assistant.
6. Go to **Settings -> Devices & services -> Add integration** and search for **Open-Meteo Snow Forecast**.

### Option 2: Local Manual Installation (Symlink or Copy)

1. Copy or symlink `custom_components/open_meteo_snow` into your Home Assistant `config/custom_components/` directory:

   ```bash
   # Symlink (recommended for local development)
   mkdir -p /home/homeassistant/.homeassistant/custom_components
   ln -sfn /home/tzwickl/documents/projects/controllers/home_assistant/custom_components_repos/open_meteo_snow/custom_components/open_meteo_snow /home/homeassistant/.homeassistant/custom_components/open_meteo_snow
   ```

   Or copy instead of symlinking:

   ```bash
   mkdir -p /home/homeassistant/.homeassistant/custom_components
   cp -r /home/tzwickl/documents/projects/controllers/home_assistant/custom_components_repos/open_meteo_snow/custom_components/open_meteo_snow /home/homeassistant/.homeassistant/custom_components/
   ```

2. Restart Home Assistant.
3. Go to **Settings -> Devices & services -> Add integration** and search for **Open-Meteo Snow Forecast**.
