from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from projet_velo.command import history
from projet_velo.errors import UsageError
from projet_velo.models import Snapshot


def creer_releves(*minutes):
    origine = datetime(2026, 12, 10, 9)
    return [Snapshot(origine + timedelta(minutes=minute), []) for minute in minutes]


def test_decouper_periodes_splits_only_when_gap_exceeds_threshold():
    periodes = history.decouper_periodes(creer_releves(0, 2, 10), 120)

    assert [(periode.number, periode.n_snapshots) for periode in periodes] == [(1, 2), (2, 1)]
    assert periodes[0].start.minute == 0
    assert periodes[0].end.minute == 2


def test_filtrer_periodes_includes_overlapping_days():
    periodes = history.decouper_periodes(creer_releves(0, 2, 10), 120)

    assert history.filtrer_periodes(periodes, date(2026, 12, 10), date(2026, 12, 10)) == periodes
    assert history.filtrer_periodes(periodes, date(2026, 12, 11), None) == []


def test_convertir_jour_and_formater_duree():
    assert history.convertir_jour("2026-12-10") == date(2026, 12, 10)
    assert history.convertir_jour(None) is None
    assert history.formater_duree(timedelta(hours=3)) == "3 h 00"
    with pytest.raises(UsageError):
        history.convertir_jour("not-a-date")


def test_run_rejects_reversed_dates(monkeypatch, configuration, tmp_path):
    monkeypatch.setattr(history, "contexte", lambda: (configuration, tmp_path))

    with pytest.raises(UsageError, match="après"):
        history.run(SimpleNamespace(date_from="2026-12-11", date_to="2026-12-10"))


def test_run_reads_all_history_then_logs_filtered_periods(
    monkeypatch, configuration, tmp_path, caplog
):
    monkeypatch.setattr(history, "contexte", lambda: (configuration, tmp_path))
    monkeypatch.setattr(history.storage, "read_history", lambda _: creer_releves(0, 2))
    with caplog.at_level("INFO"):
        history.run(SimpleNamespace(date_from=None, date_to=None))

    assert "Historique V'Lille : 1 période(s), 2 relevé(s)" in caplog.text
