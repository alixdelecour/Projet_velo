import logging
from datetime import datetime
from types import SimpleNamespace

from projet_velo.command import alerts


def test_compute_alerts_separates_categories_and_sorts_ids(statuses):
    results = alerts.compute_alerts(statuses, low_bikes=2, low_docks=2)

    assert [item.station_id for item in results.out_of_service] == ["003"]
    assert [item.station_id for item in results.empty] == ["001"]
    assert [item.station_id for item in results.full] == ["002"]
    assert not results.is_empty()
    assert alerts.compute_alerts([], 2, 2).is_empty()


def test_out_of_service_reason_reports_all_disabled_flags(statuses):
    assert alerts.motif_hors_service(statuses[2]) == "non installée"
    statuses[2].is_renting = False
    statuses[2].is_returning = False
    assert alerts.motif_hors_service(statuses[2]) == (
        "non installée, location arrêtée, retour arrêté"
    )


def test_run_resolves_thresholds_and_prints_station_names(
    monkeypatch, config, statuses, caplog
):
    monkeypatch.setattr(alerts, "contexte", lambda: (config, "net"))
    monkeypatch.setattr(alerts, "avertir_si_ancien", lambda *_: None)
    monkeypatch.setattr(alerts, "noms_stations", lambda _: {"001": "République", "002": "Gare"})
    monkeypatch.setattr(alerts.gbfs, "telecharger_flux", lambda _: {"last_updated": 1796891400})
    monkeypatch.setattr(alerts.gbfs, "lire_etats", lambda _: statuses)

    with caplog.at_level(logging.INFO):
        alerts.run(SimpleNamespace(low_bikes=0, low_docks=0))

    assert "001" in caplog.text
    assert "Gare" in caplog.text
    assert "HORS SERVICE" in caplog.text


def test_afficher_panneau_shows_no_alerts(caplog):
    with caplog.at_level(logging.INFO):
        alerts._afficher_panneau("V'Lille", datetime(2026, 12, 10), [])

    assert "Aucune alerte actuellement." in caplog.text
