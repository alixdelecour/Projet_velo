import logging
from types import SimpleNamespace

import pytest

from projet_velo.command import favorites
from projet_velo.errors import UsageError


def creer_arguments(action=None, identifiant_station=None):
    return SimpleNamespace(action=action, station_id=identifiant_station)


def preparer_favoris(monkeypatch, configuration, dossier_reseau, noms, favoris_actuels=None):
    favoris_enregistres = []
    monkeypatch.setattr(favorites, "contexte", lambda: (configuration, dossier_reseau))
    monkeypatch.setattr(
        favorites.storage,
        "load_favorites",
        lambda _: list(favoris_actuels or []),
    )
    monkeypatch.setattr(favorites, "noms_stations", lambda _: noms)
    monkeypatch.setattr(
        favorites.storage,
        "save_favorites",
        lambda _dossier, liste: favoris_enregistres.append(list(liste)),
    )
    return favoris_enregistres


def test_etat_station_prioritizes_service_and_availability(etats_stations):
    assert favorites.etat_station(etats_stations[0], 2, 2) == "vide"
    assert favorites.etat_station(etats_stations[1], 2, 2) == "pleine"
    assert favorites.etat_station(etats_stations[2], 2, 2) == "hors service"


def test_add_and_remove_favorite(monkeypatch, configuration, tmp_path, caplog):
    favoris_enregistres = preparer_favoris(
        monkeypatch, configuration, tmp_path, {"001": "République"}, []
    )

    with caplog.at_level(logging.INFO):
        favorites.run(creer_arguments("add", "001"))
    assert favoris_enregistres == [["001"]]
    assert "Ajouté" in caplog.text

    favoris_enregistres = preparer_favoris(
        monkeypatch, configuration, tmp_path, {"001": "République"}, ["001"]
    )
    favorites.run(creer_arguments("remove", "001"))
    assert favoris_enregistres == [[]]


@pytest.mark.parametrize(
    ("action", "identifiant_station", "favoris_actuels", "message_attendu"),
    [
        ("add", "404", [], "Station inconnue"),
        ("add", "001", ["001"], "déjà dans les favoris"),
        ("remove", "001", [], "pas dans les favoris"),
    ],
)
def test_favorites_reject_invalid_changes(
    monkeypatch,
    configuration,
    tmp_path,
    action,
    identifiant_station,
    favoris_actuels,
    message_attendu,
):
    preparer_favoris(
        monkeypatch, configuration, tmp_path, {"001": "République"}, favoris_actuels
    )

    with pytest.raises(UsageError, match=message_attendu):
        favorites.run(creer_arguments(action, identifiant_station))


def test_clear_saves_empty_list(monkeypatch, configuration, tmp_path):
    favoris_enregistres = preparer_favoris(
        monkeypatch, configuration, tmp_path, {}, ["001"]
    )

    favorites.run(creer_arguments("clear"))

    assert favoris_enregistres == [[]]


def test_add_rejects_more_than_max_favorites(monkeypatch, configuration, tmp_path):
    favoris_actuels = [
        str(identifiant) for identifiant in range(favorites.MAX_FAVORIS)
    ]
    preparer_favoris(
        monkeypatch, configuration, tmp_path, {"001": "République"}, favoris_actuels
    )

    with pytest.raises(UsageError, match="10 maximum"):
        favorites.run(creer_arguments("add", "001"))


def test_display_favorites_marks_station_without_status(
    monkeypatch, configuration, tmp_path, etats_stations, caplog
):
    preparer_favoris(
        monkeypatch, configuration, tmp_path, {"404": "Station retirée"}, ["404"]
    )
    monkeypatch.setattr(favorites.gbfs, "telecharger_flux", lambda _: {})
    monkeypatch.setattr(favorites.gbfs, "lire_etats", lambda _: etats_stations)

    with caplog.at_level(logging.INFO):
        favorites.run(creer_arguments())

    assert "pas de données" in caplog.text
    assert "Station retirée" in caplog.text
