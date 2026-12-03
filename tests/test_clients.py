import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from smart_dashboard.backend.spotify_client import SpotifyClient
from smart_dashboard.backend.weather_client import WeatherClient


class ClientTests(unittest.TestCase):
    @patch("smart_dashboard.backend.weather_client.requests.get")
    def test_explicit_weather_location_skips_ip_lookup(self, get):
        response = get.return_value
        response.json.return_value = {
            "current": {
                "time": "2030-02-01T10:00",
                "temperature_2m": 12.5,
                "relative_humidity_2m": 86,
                "weather_code": 95,
            },
            "hourly": {
                "time": ["2030-02-01T10:00"],
                "temperature_2m": [None],
                "precipitation_probability": [90],
                "weather_code": [95],
            },
            "daily": {
                "time": [],
                "temperature_2m_max": [],
                "temperature_2m_min": [],
                "weather_code": [],
            },
        }
        data = WeatherClient((47.6062, -122.3321, "Seattle")).fetch_full_weather()
        self.assertEqual(data["city"], "Seattle")
        self.assertEqual(data["condition_desc"], "Thunderstorm")
        self.assertIsNone(data["hourly"][0][1])
        get.assert_called_once()
        self.assertEqual(get.call_args.kwargs["params"]["timezone"], "auto")
        response.raise_for_status.assert_called_once()

    def test_legacy_spotify_credentials_and_missing_cache(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict(os.environ, clear=True),
        ):
            (Path(directory) / "__secret_key__").write_text(
                "ClientID='sample-id'\nClientSecret=\"sample-secret\"\n",
                encoding="utf-8",
            )
            client = SpotifyClient(directory)
            self.assertEqual(client.oauth.client_id, "sample-id")
            self.assertEqual(client.oauth.client_secret, "sample-secret")
            client.sp = Mock()
            with patch.object(client.oauth, "get_access_token") as prompt:
                self.assertIn(
                    "--authorize-spotify", client.fetch_current_playback()["error"]
                )
                prompt.assert_not_called()
            client.sp.current_playback.assert_not_called()
