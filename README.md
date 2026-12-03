# Raspberry Pi Smart Dashboard

A PyQt6 desktop dashboard for a Raspberry Pi 4B and a 1920 × 480 display. An animated clock stays on the left while you switch between system metrics, weather, and Spotify playback on the right.

![Smart Dashboard showing the clock and system metrics with sample data](docs/dashboard-preview.png)

| Panel | What it shows |
| --- | --- |
| Clock | Local time, date, and the current temperature in your forecast city |
| Performance | CPU load, temperature and frequency when available, RAM, disk, local IP, and network throughput |
| Weather | Current conditions, an hourly outlook sampled every three hours, and a seven-day forecast from Open-Meteo |
| Spotify | Track details, cover art, progress, and controls for an active Spotify device |

## Quick start

Use Python 3.11 or newer with a graphical desktop session.

```bash
git clone https://github.com/mangoz34/Raspberry-Pi-Final.git
cd Raspberry-Pi-Final
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m smart_dashboard --offline --windowed
```

Offline mode runs the clock and local metrics with weather and Spotify disabled. Remove `--offline` to use live integrations, and omit `--windowed` to launch fullscreen. The original `python main.py` launcher also works. Run `python -m smart_dashboard --help` for all options.

### Raspberry Pi OS

If pip cannot install PyQt6 on your Pi, use the distribution's Qt bindings. The PyPI Qt 6.10.2 runtime wheel for Linux ARM64 requires glibc 2.39 or newer. Use a separate environment for the system Qt installation.

```bash
sudo apt update
sudo apt install python3-venv python3-pyqt6 fonts-dejavu-core fonts-noto-color-emoji
python3 -m venv --system-site-packages dashboard_env
source dashboard_env/bin/activate
python -m pip install psutil==7.2.2 requests==2.32.5 spotipy==2.26.0
python -m smart_dashboard
```

The interface uses wide-screen dimensions. Local metrics also work on other desktops that can run PyQt6. Raspberry Pi model, temperature, and frequency readings depend on the host's available sensors.

### Weather

By default, the app looks up your approximate location once using your public IP through the original ip-api.com HTTP endpoint, then requests the forecast from Open-Meteo over HTTPS. Pass coordinates to skip the IP lookup and use the same city on every launch.

```bash
python -m smart_dashboard --location 47.6062 -122.3321 "Seattle"
```

See the [Open-Meteo forecast documentation](https://open-meteo.com/en/docs) for details on forecast data.

### Spotify

1. Create a Web API app in the [Spotify developer dashboard](https://developer.spotify.com/dashboard). Register `http://127.0.0.1:8888/callback` as its redirect URI.
2. Set `SPOTIPY_CLIENT_ID` and `SPOTIPY_CLIENT_SECRET` in your environment. Existing checkouts can keep using an untracked `__secret_key__` file in the repo root with `ClientID=...` and `ClientSecret=...`. Both formats use the same local `.cache` token file.
3. Run `python -m smart_dashboard --authorize-spotify` in the same desktop session and complete the browser sign-in. Then start the dashboard normally and start playback in Spotify.

Spotify playback controls require Premium and an active playback device. See Spotify's [redirect URI requirements](https://developer.spotify.com/documentation/web-api/concepts/redirect_uri) and [playback API documentation](https://developer.spotify.com/documentation/web-api/reference/start-a-users-playback).

## Controls

| Input | Action |
| --- | --- |
| Left or right arrow | Switch between Performance, Weather, and Spotify |
| Horizontal drag outside the Spotify cover | Switch panels |
| Vertical drag or mouse wheel on Weather | Switch between hourly and daily forecasts |
| Tap Spotify cover | Pause or resume playback |
| Swipe left or right on the Spotify cover | Next or previous track, respectively |
| Esc | Close the dashboard |

## Project layout

| Path | Purpose |
| --- | --- |
| [`smart_dashboard/__main__.py`](smart_dashboard/__main__.py) | CLI, logging, and app startup |
| [`smart_dashboard/ui/`](smart_dashboard/ui/) | Dashboard window, background refresh scheduling, clock, and tabs |
| [`smart_dashboard/backend/`](smart_dashboard/backend/) | Hardware metrics and API clients |
| [`smart_dashboard/assets/`](smart_dashboard/assets/) | Bundled images |
| [`smart_dashboard/config.py`](smart_dashboard/config.py) | Paths and optional clock background settings |
| [`tests/`](tests/) | Client and dashboard regression tests |

To enable the bundled clock background, set `SET_BACKGROUND_IMAGE = True` in `smart_dashboard/config.py`. To see refresh diagnostics, start with `--verbose`.

## Development

Run the checks below from the repo root. The test suite uses an offscreen Qt app and stub API responses, so it can run without Pi hardware or Spotify credentials.

```bash
python -m pip install ruff==0.17.6
ruff check --select E4,E7,E9,F,I .
ruff format --check .
python -m unittest discover -s tests -v
```

See [Contributing](CONTRIBUTING.md) for commit and pull request conventions. The project is distributed under the [MIT License](LICENSE).
