import logging
from types import SimpleNamespace

import pytest

from projet_velo.command import favorites
from projet_velo.errors import UsageError


def args(action=None, station_id=None):
    return SimpleNamespace(action=action, station_id=station_id)


def setup_favorites(monkeypatch, config, net_dir, names, current=None):
    saved = []
    monkeypatch.setattr(favorites, "contexte", lambda: (config, net_dir))
    monkeypatch.setattr(favorites.storage, "load_favorites", lambda _: list(current or []))
    monkeypatch.setattr(favorites, "noms_stations", lambda _: names)
    monkeypatch.setattr(
        favorites.storage, "save_favorites", lambda _, value: saved.append(list(value))
    )
    return saved


def test_etat_station_prioritizes_service_and_availability(statuses):
    assert favorites.etat_station(statuses[0], 2, 2) == "vide"
    assert favorites.etat_station(statuses[1], 2, 2) == "pleine"
    assert favorites.etat_station(statuses[2], 2, 2) == "hors service"


def test_add_and_remove_favorite(monkeypatch, config, tmp_path, caplog):
    saved = setup_favorites(monkeypatch, config, tmp_path, {"001": "République"}, [])

    with caplog.at_level(logging.INFO):
        favorites.run(args("add", "001"))
    assert saved == [["001"]]
    assert "Ajouté" in caplog.text

    saved = setup_favorites(monkeypatch, config, tmp_path, {"001": "République"}, ["001"])
    favorites.run(args("remove", "001"))
    assert saved == [[]]


@pytest.mark.parametrize(
    ("action", "station_id", "current", "expected"),
    [
        ("add", "404", [], "Station inconnue"),
        ("add", "001", ["001"], "déjà dans les favoris"),
        ("remove", "001", [], "pas dans les favoris"),
    ],
)
def test_favorites_reject_invalid_changes(
    monkeypatch, config, tmp_path, action, station_id, current, expected
):
    setup_favorites(monkeypatch, config, tmp_path, {"001": "République"}, current)

    with pytest.raises(UsageError, match=expected):
        favorites.run(args(action, station_id))


def test_clear_saves_empty_list(monkeypatch, config, tmp_path):
    saved = setup_favorites(monkeypatch, config, tmp_path, {}, ["001"])

    favorites.run(args("clear"))

    assert saved == [[]]


def test_add_rejects_more_than_max_favorites(monkeypatch, config, tmp_path):
    current = [str(identifier) for identifier in range(favorites.MAX_FAVORIS)]
    setup_favorites(
        monkeypatch, config, tmp_path, {"001": "République"}, current
    )

    with pytest.raises(UsageError, match="10 maximum"):
        favorites.run(args("add", "001"))


def test_display_favorites_marks_station_without_status(
    monkeypatch, config, tmp_path, statuses, caplog
):
    setup_favorites(monkeypatch, config, tmp_path, {"404": "Station retirée"}, ["404"])
    monkeypatch.setattr(favorites.gbfs, "telecharger_flux", lambda _: {})
    monkeypatch.setattr(favorites.gbfs, "lire_etats", lambda _: statuses)

    with caplog.at_level(logging.INFO):
        favorites.run(args())

    assert "pas de données" in caplog.text
    assert "Station retirée" in caplog.text
