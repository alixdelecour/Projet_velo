import json
import logging

import pytest

from projet_velo.command import station
from projet_velo.errors import VeloError


def test_charger_stations_from_json(tmp_path, donnees_stations):
    chemin = tmp_path / "stations.json"
    chemin.write_text(json.dumps(donnees_stations), encoding="utf-8")

    stations_chargees = station.charger_stations(str(chemin))

    assert [station_chargee.station_id for station_chargee in stations_chargees] == [
        "001",
        "002",
        "003",
    ]


def test_charger_stations_reports_missing_and_invalid_files(tmp_path):
    with pytest.raises(VeloError, match="introuvable"):
        station.charger_stations(str(tmp_path / "missing.json"))

    fichier_invalide = tmp_path / "invalid.json"
    fichier_invalide.write_text("{", encoding="utf-8")
    with pytest.raises(VeloError, match="Erreur lors de la lecture"):
        station.charger_stations(str(fichier_invalide))


def test_rechercher_stations_is_partial_case_and_accent_insensitive(stations):
    stations_trouvees = station.rechercher_stations(stations, "REPUBLIQUE")

    assert [station_trouvee.station_id for station_trouvee in stations_trouvees] == ["001"]
    assert station.rechercher_stations(stations, "theatre")[0].station_id == "003"
    assert station.rechercher_stations(stations, "unknown") == []


def test_afficher_stations_handles_empty_and_nonempty_lists(stations, caplog):
    with caplog.at_level(logging.INFO):
        station.afficher_stations([])
        station.afficher_stations(stations[:1])

    assert "Aucune station trouvée." in caplog.text
    assert "001   République - Beaux Arts" in caplog.text


def test_station_search_command_loads_and_displays(monkeypatch, stations):
    stations_affichees = []
    monkeypatch.setattr(station, "charger_stations", lambda _: stations)
    monkeypatch.setattr(station, "afficher_stations", stations_affichees.append)

    station.commande_station_search("gare")

    assert [
        [station_trouvee.station_id for station_trouvee in groupe]
        for groupe in stations_affichees
    ] == [["002"]]
