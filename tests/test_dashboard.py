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


def test_tableau_favoris_handles_missing_station_and_previous_status(statuses):
    table = dashboard._tableau_favoris(
        ["001", "missing"], {"001": "République"}, statuses[:1], statuses[:1]
    )
    console = Console(record=True, width=100)
    console.print(table)
    rendered = console.export_text()

    assert "République" in rendered
    assert "0 (=)" in rendered
    assert "indisponible" in rendered


def test_tableau_alertes_paginates_and_handles_empty():
    table = dashboard._tableau_alertes(
        [("Peu de vélos", "001", "République", "0 vélo(s)")], 0, 1
    )
    console = Console(record=True, width=100)
    console.print(table)
    assert "Alertes 1–1 / 1" in console.export_text()
    assert "Aucune alerte actuellement." in dashboard._tableau_alertes([], 0, 10).plain


def test_composer_tableau_bord_displays_pending_state():
    view = dashboard._composer_tableau_bord(
        "V'Lille", 60, 30, None, None, [], {}, [], 0, 10, None
    )
    console = Console(record=True, width=100)
    console.print(view)

    assert "En attente des données" in console.export_text()


def test_dashboard_run_rejects_too_fast_refresh(monkeypatch, config, tmp_path):
    monkeypatch.setattr(dashboard, "contexte", lambda: (config, tmp_path))

    with pytest.raises(UsageError, match="au moins 60"):
        dashboard.run(type("Options", (), {"intervalle": 30})())


def test_telecharger_releve_uses_gbfs_conversion(monkeypatch, station_status):
    monkeypatch.setattr(dashboard.gbfs, "telecharger_flux", lambda _: station_status)

    snapshot = dashboard._telecharger_releve()

    assert isinstance(snapshot, Snapshot)
    assert len(snapshot.statuses) == 3
    assert snapshot.timestamp.year == datetime.fromtimestamp(1796891400).year
