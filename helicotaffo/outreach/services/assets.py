from pathlib import Path

from django.conf import settings

from outreach.exceptions import MissingConfiguration


def asset_path(filename: str) -> Path:
    path = settings.ASSETS_DIR / filename
    if not path.is_file():
        raise MissingConfiguration(f"Missing asset: {filename}")

    return path


def read_asset(filename: str) -> str:
    return asset_path(filename).read_text(encoding="utf-8")
