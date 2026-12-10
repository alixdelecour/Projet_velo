import json
from pathlib import Path

import pytest

from projet_velo.gbfs import lire_etats, lire_stations

DOSSIER_DONNEES = Path(__file__).parent / "data"


@pytest.fixture
def donnees_stations():
    return json.loads(
        (DOSSIER_DONNEES / "station_information.json").read_text(encoding="utf-8")
    )


@pytest.fixture
def donnees_etats():
    return json.loads((DOSSIER_DONNEES / "station_status.json").read_text(encoding="utf-8"))


@pytest.fixture
def manifeste_flux():
    return json.loads((DOSSIER_DONNEES / "gbfs.json").read_text(encoding="utf-8"))


@pytest.fixture
def stations(donnees_stations):
    return lire_stations(donnees_stations)


@pytest.fixture
def etats_stations(donnees_etats):
    return lire_etats(donnees_etats)


@pytest.fixture
def configuration():
    return {
        "network": {"name": "V'Lille", "gbfs_url": "https://example.test/gbfs.json"},
        "data": {"folder": "data"},
        "refresh": {"max_age_days": 7},
        "collect": {"interval_seconds": 120},
        "alerts": {"low_bikes": 2, "low_docks": 2},
        "dashboard": {"refresh_seconds": 60},
        "logging": {"level": "INFO"},
    }
