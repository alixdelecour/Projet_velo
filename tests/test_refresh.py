import logging
from datetime import UTC, datetime

from projet_velo.command import refresh


def test_read_last_updated_accepts_epoch_and_iso_string():
    epoch = refresh.read_last_updated({"last_updated": 1796891400})
    iso = refresh.read_last_updated({"last_updated": "2026-12-10T09:00:00+01:00"})

    assert epoch.tzinfo is not None
    assert iso == datetime(2026, 12, 10, 8, tzinfo=UTC).astimezone()


def test_run_downloads_and_saves_all_rare_feeds(monkeypatch, tmp_path, caplog):
    saved = []
    monkeypatch.setattr(refresh, "contexte", lambda: ({}, tmp_path))
    monkeypatch.setattr(
        refresh.storage, "RARE_FEEDS", ("station_information", "system_information")
    )
    monkeypatch.setattr(refresh.gbfs, "telecharger_flux", lambda name: {"feed": name})
    monkeypatch.setattr(refresh.storage, "save_rare_feeds", lambda directory, feeds: saved.append((directory, feeds)))

    with caplog.at_level(logging.INFO):
        refresh.run()

    assert saved == [
        (tmp_path, {
            "station_information": {"feed": "station_information"},
            "system_information": {"feed": "system_information"},
        })
    ]
    assert "actualisées" in caplog.text
