"""Run the dashboard or authorize its Spotify connection."""

import argparse
import logging
import sys

from smart_dashboard.backend.spotify_client import SpotifyClient
from smart_dashboard.backend.weather_client import WeatherClient


def main(argv=None):
    parser = argparse.ArgumentParser(description="Raspberry Pi Smart Dashboard")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--offline", action="store_true", help="Disable weather and Spotify requests."
    )
    mode.add_argument(
        "--authorize-spotify",
        action="store_true",
        help="Authorize Spotify in a browser and exit.",
    )
    parser.add_argument(
        "--windowed", action="store_true", help="Open a regular desktop window."
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Enable informational logs."
    )
    parser.add_argument(
        "--location",
        nargs=3,
        metavar=("LAT", "LON", "CITY"),
        help="Use explicit coordinates and a city label instead of IP geolocation.",
    )
    args = parser.parse_args(argv)
    location = None
    if args.location:
        try:
            latitude, longitude = map(float, args.location[:2])
            if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                raise ValueError
        except ValueError:
            parser.error(
                "--location requires latitude in [-90, 90] and longitude in [-180, 180]."
            )
        location = latitude, longitude, args.location[2]

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if args.authorize_spotify:
        return 0 if SpotifyClient().authorize() else 1

    from PyQt6.QtWidgets import QApplication

    from smart_dashboard.ui.dashboard import DashboardWindow

    app = QApplication([sys.argv[0]])
    weather = None if args.offline else WeatherClient(location)
    spotify = None if args.offline else SpotifyClient()
    window = DashboardWindow(weather, spotify, windowed=args.windowed)
    if args.windowed:
        window.show()
    else:
        window.showFullScreen()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
