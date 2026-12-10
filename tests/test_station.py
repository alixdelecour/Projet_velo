import json
import logging

import pytest

from projet_velo.command import station
from projet_velo.errors import VeloError


def test_charger_stations_from_json(tmp_path, station_information):
    path = tmp_path / "stations.json"
    path.write_text(json.dumps(station_information), encoding="utf-8")

    loaded = station.charger_stations(str(path))

    assert [item.station_id for item in loaded] == ["001", "002", "003"]


def test_charger_stations_reports_missing_and_invalid_files(tmp_path):
    with pytest.raises(VeloError, match="introuvable"):
        station.charger_stations(str(tmp_path / "missing.json"))

    invalid = tmp_path / "invalid.json"
    invalid.write_text("{", encoding="utf-8")
    with pytest.raises(VeloError, match="Erreur lors de la lecture"):
        station.charger_stations(str(invalid))


def test_rechercher_stations_is_partial_case_and_accent_insensitive(stations):
    found = station.rechercher_stations(stations, "REPUBLIQUE")

    assert [item.station_id for item in found] == ["001"]
    assert station.rechercher_stations(stations, "theatre")[0].station_id == "003"
    assert station.rechercher_stations(stations, "unknown") == []


def test_afficher_stations_handles_empty_and_nonempty_lists(stations, caplog):
    with caplog.at_level(logging.INFO):
        station.afficher_stations([])
        station.afficher_stations(stations[:1])

    assert "Aucune station trouvée." in caplog.text
    assert "001   République - Beaux Arts" in caplog.text


def test_station_search_command_loads_and_displays(monkeypatch, stations):
    displayed = []
    monkeypatch.setattr(station, "charger_stations", lambda _: stations)
    monkeypatch.setattr(station, "afficher_stations", displayed.append)

    station.commande_station_search("gare")

    assert [[item.station_id for item in group] for group in displayed] == [["002"]]
