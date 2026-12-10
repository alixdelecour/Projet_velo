import logging
from types import SimpleNamespace

from projet_velo.command import status


def test_calculer_statistiques_handles_service_and_zero_capacity(etats_stations):
    statistiques = status.calculer_statistiques(etats_stations)

    assert statistiques.total == 3
    assert statistiques.en_service == 2
    assert statistiques.hors_service == 1
    assert statistiques.vides == 2
    assert statistiques.pleines == 2
    assert statistiques.velos == 5
    assert statistiques.places_libres == 10
    assert statistiques.taux_remplissage == 33
    assert status.calculer_statistiques([]).taux_remplissage == 0


def test_run_uses_live_feed_and_logs_summary(
    monkeypatch, configuration, etats_stations, caplog
):
    monkeypatch.setattr(status, "contexte", lambda: (configuration, "net"))
    monkeypatch.setattr(status, "avertir_si_ancien", lambda *_: None)
    monkeypatch.setattr(status.gbfs, "telecharger_flux", lambda _: {"last_updated": 1796891400})
    monkeypatch.setattr(status.gbfs, "lire_etats", lambda _: etats_stations)

    with caplog.at_level(logging.INFO):
        status.run(SimpleNamespace())

    assert "V'Lille" in caplog.text
    assert "en service 2 / 3" in caplog.text
    assert "disponibles 5" in caplog.text
