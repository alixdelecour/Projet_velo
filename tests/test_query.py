from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from projet_velo.command import query
from projet_velo.errors import UsageError
from projet_velo.models import Period, Snapshot, StationStatus


def creer_etat(identifiant_station, velos, places, en_service=True):
    return StationStatus(identifiant_station, places, velos, en_service, True, True, None)


def creer_releves():
    lundi = datetime(2026, 12, 7, 8)
    return [
        Snapshot(lundi, [creer_etat("001", 0, 5), creer_etat("002", 4, 0, False)]),
        Snapshot(lundi + timedelta(hours=1), [creer_etat("001", 2, 3)]),
    ]


def creer_arguments_requete(**remplacements):
    valeurs = {
        "date": None,
        "date_from": None,
        "date_to": None,
        "period": None,
        "days": None,
        "hours": None,
        "metric": ["avg_bikes"],
        "station": None,
        "by": None,
        "top": None,
    }
    valeurs.update(remplacements)
    return SimpleNamespace(**valeurs)


def test_convert_dates_days_and_hours():
    assert query.convertir_date_heure("2026-12-07 08:00") == datetime(2026, 12, 7, 8)
    assert query.convertir_date_heure("2026-12-07", fin_de_journee=True).hour == 23
    assert query.convertir_jours(["weekdays,sun", "tue"]) == {0, 1, 2, 3, 4, 6}
    assert query.convertir_heures("7-9") == (7, 9)
    with pytest.raises(UsageError):
        query.convertir_jours(["funday"])
    with pytest.raises(UsageError):
        query.convertir_heures("9-7")


def test_selectionner_combines_period_day_and_hour_filters():
    releves = creer_releves()
    periode = Period(1, releves[0].timestamp, releves[-1].timestamp, 2)

    selection = query.selectionner(
        releves,
        [periode],
        creer_arguments_requete(period=[1], days=["mon"], hours="8-9"),
    )

    assert selection == releves[:1]


def test_calculer_excludes_out_of_service_from_rates_and_sorts_stations():
    resultats = query.calculer(creer_releves(), ["avg_bikes", "empty_rate"], "station", None)

    assert resultats["001"]["avg_bikes"] == 1
    assert resultats["001"]["empty_rate"] == 0.5
    assert resultats["002"]["empty_rate"] is None
    assert query.trier(resultats, ["avg_bikes"], "station", 1)[0][0] == "002"
    assert query.formater_valeur("empty_rate", 0.5) == "50 %"
    assert query.formater_valeur("avg_bikes", None) == "—"


def test_selectionner_rejects_unknown_period_and_bad_date():
    with pytest.raises(UsageError, match="inconnue"):
        query.selectionner([], [Period(1, datetime(2026, 1, 1), datetime(2026, 1, 1), 1)],
                           creer_arguments_requete(period=[2]))
    with pytest.raises(UsageError, match="Date invalide"):
        query.selectionner([], [], creer_arguments_requete(date="bad-date"))
