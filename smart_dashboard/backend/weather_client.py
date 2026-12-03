"""Get current, hourly, and daily Open-Meteo data in a single request."""

import logging

import requests

logger = logging.getLogger(__name__)

CONDITIONS = {
    (0,): ("Clear", "☀️"),
    (1, 2, 3): ("Cloudy", "⛅"),
    (45, 48): ("Foggy", "🌫️"),
    (51, 53, 55, 56, 57): ("Drizzle", "🌧️"),
    (61, 63, 65, 66, 67): ("Rain", "🌧️"),
    (71, 73, 75, 77, 85, 86): ("Snow", "❄️"),
    (80, 81, 82): ("Showers", "🌦️"),
    (95, 96, 99): ("Thunderstorm", "⛈️"),
}


def weather_condition(code):
    for codes, condition in CONDITIONS.items():
        if code in codes:
            return condition
    return "Unknown", "☁️"


class WeatherClient:
    def __init__(self, location=None):
        self.location = location

    def _detect_location(self):
        response = requests.get("http://ip-api.com/json/", timeout=5)
        response.raise_for_status()
        data = response.json()
        if data.get("status") != "success":
            raise ValueError("IP geolocation failed")
        return data["lat"], data["lon"], data["city"]

    def fetch_full_weather(self):
        try:
            if self.location is None:
                self.location = self._detect_location()
            latitude, longitude, city = self.location
            response = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,relative_humidity_2m,weather_code",
                    "hourly": "temperature_2m,precipitation_probability,weather_code",
                    "daily": "weather_code,temperature_2m_max,temperature_2m_min",
                    "timezone": "auto",
                },
                timeout=5,
            )
            response.raise_for_status()
            data = response.json()
            current = data["current"]
            hourly = data["hourly"]
            daily = data["daily"]
            description, icon = weather_condition(current["weather_code"])
            return {
                "city": city,
                "current": {
                    "time": current["time"],
                    "temp": current["temperature_2m"],
                    "humidity": current["relative_humidity_2m"],
                    "code": current["weather_code"],
                    "icon": icon,
                },
                "condition_desc": description,
                "hourly": list(
                    zip(
                        hourly["time"],
                        hourly["temperature_2m"],
                        hourly["precipitation_probability"],
                        hourly["weather_code"],
                    )
                ),
                "daily": list(
                    zip(
                        daily["time"],
                        daily["temperature_2m_max"],
                        daily["temperature_2m_min"],
                        daily["weather_code"],
                    )
                ),
            }
        except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
            logger.warning("Weather refresh failed: %s", exc)
            return {
                "error": "Weather unavailable. Check your connection or set --location."
            }
