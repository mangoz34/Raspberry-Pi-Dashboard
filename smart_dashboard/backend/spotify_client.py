"""Read and control an existing Spotify playback session."""

import logging
import os
from pathlib import Path

import requests
import spotipy
from spotipy.cache_handler import CacheFileHandler
from spotipy.oauth2 import SpotifyOAuth

from smart_dashboard.config import PROJECT_DIR

logger = logging.getLogger(__name__)

REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPE = (
    "user-read-playback-state user-read-currently-playing user-modify-playback-state"
)
API_ERRORS = (
    requests.RequestException,
    spotipy.SpotifyException,
    spotipy.SpotifyOauthError,
)


class SpotifyClient:
    def __init__(self, base_dir=PROJECT_DIR):
        base_dir = Path(base_dir)
        credentials = self._read_legacy_credentials(base_dir / "__secret_key__")
        client_id = os.environ.get("SPOTIPY_CLIENT_ID") or credentials.get("ClientID")
        client_secret = os.environ.get("SPOTIPY_CLIENT_SECRET") or credentials.get(
            "ClientSecret"
        )

        self.oauth = None
        self.sp = None
        if client_id and client_secret:
            self.oauth = SpotifyOAuth(
                client_id=client_id,
                client_secret=client_secret,
                redirect_uri=REDIRECT_URI,
                scope=SCOPE,
                cache_handler=CacheFileHandler(cache_path=str(base_dir / ".cache")),
                requests_timeout=5,
            )
            self.sp = spotipy.Spotify(requests_timeout=5, retries=0, status_retries=0)

    @property
    def is_configured(self):
        return self.oauth is not None

    @staticmethod
    def _read_legacy_credentials(path):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeError):
            logger.warning("Could not read the local Spotify credentials file.")
            return {}

        credentials = {}
        for line in lines:
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                credentials[key.strip()] = value.strip().strip("\"'")
        return credentials

    def authorize(self):
        if not self.is_configured:
            logger.error(
                "Set SPOTIPY_CLIENT_ID and SPOTIPY_CLIENT_SECRET or create __secret_key__."
            )
            return False
        try:
            token = self.oauth.get_access_token(as_dict=False, check_cache=False)
        except API_ERRORS:
            logger.error(
                "Spotify authorization failed. Check your app settings and connection."
            )
            return False
        if not token:
            logger.error("Spotify returned no access token.")
            return False
        logger.warning("Spotify authorization saved. You can start the dashboard now.")
        return True

    def _connect(self):
        if not self.is_configured:
            return "Set Spotify credentials and run --authorize-spotify."
        token = self.oauth.validate_token(self.oauth.cache_handler.get_cached_token())
        if token is None:
            return "Run --authorize-spotify to connect Spotify."
        self.sp.set_auth(token["access_token"])
        return None

    def fetch_current_playback(self):
        try:
            error = self._connect()
            if error:
                return {"error": error}
            playback = self.sp.current_playback()
            item = playback.get("item") if playback else None
            if not item:
                return {"idle": True}

            album = item.get("album") or {}
            artists = item.get("artists") or []
            images = album.get("images") or []
            return {
                "is_playing": playback.get("is_playing", False),
                "track_name": item.get("name") or "Unknown Track",
                "artist_name": artists[0].get("name", "Unknown Artist")
                if artists
                else "Unknown Artist",
                "album_name": album.get("name") or "Unknown Album",
                "cover_url": images[0].get("url", "") if images else "",
                "progress_ms": playback.get("progress_ms") or 0,
                "duration_ms": item.get("duration_ms") or 0,
            }
        except API_ERRORS as exc:
            return {"error": self._error_message(exc)}

    @staticmethod
    def _error_message(exc):
        status = getattr(exc, "http_status", None)
        logger.warning(
            "Spotify request failed%s.", f" (HTTP {status})" if status else ""
        )
        messages = {
            401: "Spotify session expired. Run --authorize-spotify.",
            403: "Spotify denied the request. Check Premium and your app access.",
            404: "Open Spotify and select a playback device.",
            429: "Spotify rate limit reached. Try again later.",
        }
        if isinstance(exc, spotipy.SpotifyOauthError):
            return messages[401]
        return messages.get(status, "Spotify temporarily unavailable.")

    def _command(self, method):
        try:
            error = self._connect()
            if error:
                return error
            getattr(self.sp, method)()
            return None
        except API_ERRORS as exc:
            return self._error_message(exc)

    def start_playback(self):
        return self._command("start_playback")

    def pause_playback(self):
        return self._command("pause_playback")

    def next_track(self):
        return self._command("next_track")

    def previous_track(self):
        return self._command("previous_track")
