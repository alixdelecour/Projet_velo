from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from projet_velo.command import collect
from projet_velo.errors import NetworkError, UsageError
from projet_velo.models import Snapshot


@pytest.mark.parametrize(
    ("texte", "secondes_attendues"),
    [("3h", 10800), ("30m", 1800), ("90s", 90), ("1h30m", 5400), (" 2h5s ", 7205)],
)
def test_convertir_duree_valid_values(texte, secondes_attendues):
    assert collect.convertir_duree(texte) == secondes_attendues


@pytest.mark.parametrize("texte", ["", "0s", "1s2h", "abc", "-1m"])
def test_convertir_duree_rejects_invalid_values(texte):
    with pytest.raises(UsageError):
        collect.convertir_duree(texte)


def test_convertir_date_rejects_invalid_and_past_dates():
    with pytest.raises(UsageError, match="Date invalide"):
        collect.convertir_date("tomorrow")
    with pytest.raises(UsageError, match="déjà passée"):
        collect.convertir_date("2000-01-01 00:00")


def test_collecter_once_skips_duplicate_and_appends_new_snapshot(monkeypatch, tmp_path):
    horodatage = datetime(2026, 12, 10, 9)
    releve = Snapshot(horodatage, [])
    releves_ajoutes = []
    monkeypatch.setattr(
        collect.storage,
        "last_snapshot_time",
        lambda _dossier: horodatage - timedelta(minutes=2),
    )
    monkeypatch.setattr(collect, "telecharger_releve", lambda: releve)
    monkeypatch.setattr(
        collect.storage,
        "append_snapshot",
        lambda _dossier, valeur: releves_ajoutes.append(valeur),
    )
    monkeypatch.setattr(collect, "afficher_bilan", lambda *args: None)

    collect.collecter(tmp_path, 120, une_fois=True)

    assert releves_ajoutes == [releve]


def test_collecter_once_does_not_append_duplicate(monkeypatch, tmp_path):
    horodatage = datetime(2026, 12, 10, 9)
    monkeypatch.setattr(
        collect.storage, "last_snapshot_time", lambda _dossier: horodatage
    )
    monkeypatch.setattr(collect, "telecharger_releve", lambda: Snapshot(horodatage, []))
    monkeypatch.setattr(
        collect.storage,
        "append_snapshot",
        lambda *_arguments: pytest.fail("duplicate was saved"),
    )
    monkeypatch.setattr(collect, "afficher_bilan", lambda *_arguments: None)

    collect.collecter(tmp_path, 120, une_fois=True)


def test_collecter_once_continues_after_network_error(monkeypatch, tmp_path):
    monkeypatch.setattr(collect.storage, "last_snapshot_time", lambda _dossier: None)
    monkeypatch.setattr(
        collect,
        "telecharger_releve",
        lambda: (_ for _ in ()).throw(NetworkError("offline")),
    )
    monkeypatch.setattr(collect, "afficher_bilan", lambda *_arguments: None)

    collect.collecter(tmp_path, 120, une_fois=True)


def test_run_rejects_interval_below_minimum(monkeypatch, configuration, tmp_path):
    monkeypatch.setattr(collect, "contexte", lambda: (configuration, tmp_path))

    with pytest.raises(UsageError, match="au moins 60"):
        collect.run(SimpleNamespace(interval=30, duration=None, until=None, once=True))
