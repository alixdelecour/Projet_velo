import logging
import shutil
from datetime import UTC, date, datetime
from pathlib import Path

from projet_velo import storage
from projet_velo.models import Snapshot


def test_read_history_loads_manual_csv_and_filters_dates(tmp_path):
    dossier_historique = storage.history_dir(tmp_path)
    dossier_historique.mkdir(parents=True)
    shutil.copyfile(
        Path(__file__).parent / "data" / "history.csv",
        dossier_historique / "2026-12-10.csv",
    )

    releves = storage.read_history(tmp_path)

    assert len(releves) == 2
    assert len(releves[0].statuses) == 2
    assert releves[0].statuses[0].bikes_available == 3
    assert storage.read_history(tmp_path, start=date(2026, 12, 11)) == []


def test_append_snapshot_round_trips_and_tracks_last_time(tmp_path, etats_stations):
    horodatage = datetime(2026, 12, 10, 8, tzinfo=UTC).astimezone()
    releve = Snapshot(horodatage, etats_stations[:1])
    chemin = storage.append_snapshot(tmp_path, releve)

    releves_charges = storage.read_history(tmp_path)

    assert chemin.name == "2026-12-10.csv"
    assert releves_charges[0].statuses[0].station_id == "001"
    assert storage.last_snapshot_time(tmp_path) == releve.timestamp


def test_read_history_skips_invalid_rows_with_warning(tmp_path, caplog):
    dossier_historique = storage.history_dir(tmp_path)
    dossier_historique.mkdir(parents=True)
    (dossier_historique / "2026-12-10.csv").write_text(
        "timestamp,station_id,bikes,docks,is_installed,is_renting,is_returning,last_reported\n"
        "bad-date,001,1,1,true,true,true,\n",
        encoding="utf-8",
    )

    with caplog.at_level(logging.WARNING):
        assert storage.read_history(tmp_path) == []

    assert "ligne 2 ignorée" in caplog.text


def test_favorites_round_trip_and_missing_defaults(tmp_path):
    assert storage.load_favorites(tmp_path) == []
    storage.save_favorites(tmp_path, ["001", "002"])
    assert storage.load_favorites(tmp_path) == ["001", "002"]
