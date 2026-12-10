import json
from pathlib import Path

import pytest

from projet_velo.gbfs import lire_etats, lire_stations

DATA_DIR = Path(__file__).parent / "data"


@pytest.fixture
def station_information():
    return json.loads((DATA_DIR / "station_information.json").read_text(encoding="utf-8"))


@pytest.fixture
def station_status():
    return json.loads((DATA_DIR / "station_status.json").read_text(encoding="utf-8"))


@pytest.fixture
def feed_manifest():
    return json.loads((DATA_DIR / "gbfs.json").read_text(encoding="utf-8"))


@pytest.fixture
def stations(station_information):
    return lire_stations(station_information)


@pytest.fixture
def statuses(station_status):
    return lire_etats(station_status)


@pytest.fixture
def config():
    return {
        "network": {"name": "V'Lille", "gbfs_url": "https://example.test/gbfs.json"},
        "data": {"folder": "data"},
        "refresh": {"max_age_days": 7},
        "collect": {"interval_seconds": 120},
        "alerts": {"low_bikes": 2, "low_docks": 2},
        "dashboard": {"refresh_seconds": 60},
        "logging": {"level": "INFO"},
    }
