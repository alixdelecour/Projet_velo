from unittest.mock import Mock

import pytest
import requests

from projet_velo import gbfs
from projet_velo.errors import NetworkError


def test_lire_stations_and_etats(donnees_stations, donnees_etats):
    stations = gbfs.lire_stations(donnees_stations)
    etats = gbfs.lire_etats(donnees_etats)

    assert stations[0].name == "République - Beaux Arts"
    assert stations[0].capacity == 20
    assert etats[0].bikes_available == 0
    assert etats[0].last_reported is not None


def test_telecharger_flux_fetches_manifest_and_selected_feed(
    monkeypatch, donnees_stations, manifeste_flux
):
    manifeste = Mock()
    manifeste.json.return_value = manifeste_flux
    flux = Mock()
    flux.json.return_value = donnees_stations
    requete = Mock(side_effect=[manifeste, flux])
    monkeypatch.setattr(gbfs, "load_config", lambda: {"network": {"gbfs_url": "https://example.test/gbfs"}})
    monkeypatch.setattr(gbfs.requests, "get", requete)

    assert gbfs.telecharger_flux("station_information") == donnees_stations
    assert [appel.args[0] for appel in requete.call_args_list] == [
        "https://example.test/gbfs",
        "https://example.test/station_information",
    ]


def test_telecharger_flux_reports_missing_feed_and_request_errors(monkeypatch):
    manifeste = Mock()
    manifeste.json.return_value = {"data": {"en": {"feeds": []}}}
    monkeypatch.setattr(gbfs, "load_config", lambda: {"network": {"gbfs_url": "https://example.test/gbfs"}})
    monkeypatch.setattr(
        gbfs.requests, "get", lambda *_arguments, **_options: manifeste
    )
    with pytest.raises(NetworkError, match="introuvable"):
        gbfs.telecharger_flux("missing")

    monkeypatch.setattr(
        gbfs.requests, "get", Mock(side_effect=requests.ConnectionError("offline"))
    )
    with pytest.raises(NetworkError, match="Impossible de télécharger"):
        gbfs.telecharger_flux("station_status")
