from unittest.mock import Mock

import pytest
import requests

from projet_velo import gbfs
from projet_velo.errors import NetworkError


def test_lire_stations_and_etats(station_information, station_status):
    stations = gbfs.lire_stations(station_information)
    statuses = gbfs.lire_etats(station_status)

    assert stations[0].name == "République - Beaux Arts"
    assert stations[0].capacity == 20
    assert statuses[0].bikes_available == 0
    assert statuses[0].last_reported is not None


def test_telecharger_flux_fetches_manifest_and_selected_feed(
    monkeypatch, station_information, feed_manifest
):
    manifest = Mock()
    manifest.json.return_value = feed_manifest
    feed = Mock()
    feed.json.return_value = station_information
    get = Mock(side_effect=[manifest, feed])
    monkeypatch.setattr(gbfs, "load_config", lambda: {"network": {"gbfs_url": "https://example.test/gbfs"}})
    monkeypatch.setattr(gbfs.requests, "get", get)

    assert gbfs.telecharger_flux("station_information") == station_information
    assert [call.args[0] for call in get.call_args_list] == [
        "https://example.test/gbfs",
        "https://example.test/station_information",
    ]


def test_telecharger_flux_reports_missing_feed_and_request_errors(monkeypatch):
    manifest = Mock()
    manifest.json.return_value = {"data": {"en": {"feeds": []}}}
    monkeypatch.setattr(gbfs, "load_config", lambda: {"network": {"gbfs_url": "https://example.test/gbfs"}})
    monkeypatch.setattr(gbfs.requests, "get", lambda *args, **kwargs: manifest)
    with pytest.raises(NetworkError, match="introuvable"):
        gbfs.telecharger_flux("missing")

    monkeypatch.setattr(
        gbfs.requests, "get", Mock(side_effect=requests.ConnectionError("offline"))
    )
    with pytest.raises(NetworkError, match="Impossible de télécharger"):
        gbfs.telecharger_flux("station_status")
