"""Local defaults and paths for the dashboard."""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = PACKAGE_DIR.parent
ASSETS_DIR = PACKAGE_DIR / "assets"

SET_BACKGROUND_IMAGE = False
BACKGROUND_IMAGE_PATH = ASSETS_DIR / "clock_bg.png"
