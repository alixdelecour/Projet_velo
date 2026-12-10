import logging
from datetime import UTC, datetime

from projet_velo.command import refresh


def test_read_last_updated_accepts_epoch_and_iso_string():
    horodatage_epoch = refresh.read_last_updated({"last_updated": 1796891400})
    horodatage_iso = refresh.read_last_updated(
        {"last_updated": "2026-12-10T09:00:00+01:00"}
    )

    assert horodatage_epoch.tzinfo is not None
    assert horodatage_iso == datetime(2026, 12, 10, 8, tzinfo=UTC).astimezone()


def test_run_downloads_and_saves_all_rare_feeds(monkeypatch, tmp_path, caplog):
    flux_enregistres = []
    monkeypatch.setattr(refresh, "contexte", lambda: ({}, tmp_path))
    monkeypatch.setattr(
        refresh.storage, "RARE_FEEDS", ("station_information", "system_information")
    )
    monkeypatch.setattr(
        refresh.gbfs, "telecharger_flux", lambda nom: {"feed": nom}
    )
    monkeypatch.setattr(
        refresh.storage,
        "save_rare_feeds",
        lambda dossier, flux: flux_enregistres.append((dossier, flux)),
    )

    with caplog.at_level(logging.INFO):
        refresh.run()

    assert flux_enregistres == [
        (tmp_path, {
            "station_information": {"feed": "station_information"},
            "system_information": {"feed": "system_information"},
        })
    ]
    assert "actualisées" in caplog.text
