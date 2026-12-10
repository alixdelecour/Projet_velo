from datetime import datetime

import pytest
from rich.console import Console

from projet_velo.command import dashboard
from projet_velo.errors import UsageError
from projet_velo.models import Snapshot


def test_afficher_variation_shows_initial_unchanged_and_changed_values():
    assert dashboard._afficher_variation(4, None).plain == "4"
    assert dashboard._afficher_variation(4, 4).plain == "4 (=)"
    assert dashboard._afficher_variation(6, 4).plain == "6 (+2)"
    assert dashboard._afficher_variation(2, 4).plain == "2 (-2)"


def test_tableau_favoris_handles_missing_station_and_previous_status(etats_stations):
    tableau = dashboard._tableau_favoris(
        ["001", "missing"], {"001": "République"}, etats_stations[:1], etats_stations[:1]
    )
    terminal = Console(record=True, width=100)
    terminal.print(tableau)
    affichage = terminal.export_text()

    assert "République" in affichage
    assert "0 (=)" in affichage
    assert "indisponible" in affichage


def test_tableau_alertes_paginates_and_handles_empty():
    tableau = dashboard._tableau_alertes(
        [("Peu de vélos", "001", "République", "0 vélo(s)")], 0, 1
    )
    terminal = Console(record=True, width=100)
    terminal.print(tableau)
    assert "Alertes 1–1 / 1" in terminal.export_text()
    assert "Aucune alerte actuellement." in dashboard._tableau_alertes([], 0, 10).plain


def test_tableau_alertes_keeps_column_widths_across_pages():
    lignes_alertes = [
        ("Hors service", "001", "République", "non installée, location arrêtée"),
        ("Peu de vélos", "002", "Gare", "0 vélo(s)"),
    ]

    tableau_premiere_page = dashboard._tableau_alertes(lignes_alertes, 0, 1)
    tableau_page_suivante = dashboard._tableau_alertes(lignes_alertes, 1, 1)

    assert [
        colonne.width for colonne in tableau_premiere_page.columns
    ] == [colonne.width for colonne in tableau_page_suivante.columns]
    assert tableau_premiere_page.columns[-1].width == len(
        "non installée, location arrêtée"
    )


def test_composer_tableau_bord_displays_pending_state():
    affichage = dashboard._composer_tableau_bord(
        "V'Lille", 60, 30, None, None, [], {}, [], 0, 10, None
    )
    terminal = Console(record=True, width=100)
    terminal.print(affichage)

    assert "En attente des données" in terminal.export_text()


def test_dashboard_run_rejects_too_fast_refresh(monkeypatch, configuration, tmp_path):
    monkeypatch.setattr(dashboard, "contexte", lambda: (configuration, tmp_path))

    with pytest.raises(UsageError, match="au moins 60"):
        dashboard.run(type("Options", (), {"intervalle": 30})())


def test_telecharger_releve_uses_gbfs_conversion(monkeypatch, donnees_etats):
    monkeypatch.setattr(dashboard.gbfs, "telecharger_flux", lambda _: donnees_etats)

    releve = dashboard._telecharger_releve()

    assert isinstance(releve, Snapshot)
    assert len(releve.statuses) == 3
    assert releve.timestamp.year == datetime.fromtimestamp(1796891400).year
