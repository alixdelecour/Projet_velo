from dataclasses import dataclass, field
from datetime import datetime

from projet_velo import gbfs
from projet_velo.command import avertir_si_ancien, contexte, noms_stations
from projet_velo.config import resolve
from projet_velo.models import StationStatus


@dataclass
class Alerts:
    """Stations en alerte, classées par type."""

    out_of_service: list[StationStatus] = field(default_factory=list)
    empty: list[StationStatus] = field(default_factory=list)
    full: list[StationStatus] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.out_of_service or self.empty or self.full)


def is_out_of_service(status: StationStatus) -> bool:
    """Hors service : non installée, ou location/retour impossible."""
    return not (
        status.is_installed and status.is_renting and status.is_returning
    )


def _station_id_sort_key(status: StationStatus) -> tuple[int, int | str]:
    station_id = status.station_id
    if station_id.isdigit():
        return (0, int(station_id))
    return (1, station_id)



def compute_alerts(
    statuses: list[StationStatus],
    low_bikes: int,
    low_docks: int,
) -> Alerts:
    """Classe les statuts, sans signaler deux fois une station hors service."""
    alerts = Alerts()
    for status in statuses:
        if is_out_of_service(status):
            alerts.out_of_service.append(status)
        elif status.bikes_available <= low_bikes:
            alerts.empty.append(status)
        elif status.docks_available <= low_docks:
            alerts.full.append(status)

    for group in (alerts.out_of_service, alerts.empty, alerts.full):
        group.sort(key=_station_id_sort_key)
    return alerts


def run(args) -> None:
    """Affiche les alertes des stations du réseau."""
    config, net_dir = contexte()
    avertir_si_ancien(net_dir, config)
    noms = noms_stations(net_dir)

    low_bikes = resolve(args.low_bikes, config["alerts"]["low_bikes"])
    low_docks = resolve(args.low_docks, config["alerts"]["low_docks"])

    donnees = gbfs.telecharger_flux("station_status")
    statuts = gbfs.lire_etats(donnees)
    alertes = compute_alerts(statuts, low_bikes, low_docks)
    date = datetime.fromtimestamp(donnees["last_updated"]).astimezone()

    print(f"{config['network']['name']} - alertes du {date:%d/%m/%Y à %H:%M}")
    if alertes.is_empty():
        print("Aucune alerte.")
        return

    def nom(status: StationStatus) -> str:
        return f"{status.station_id} {noms.get(status.station_id, '?')}"

    if alertes.out_of_service:
        stations = ", ".join(nom(status) for status in alertes.out_of_service)
        print(f"Hors service ({len(alertes.out_of_service)}) {stations}")
    if alertes.empty:
        stations = ", ".join(
            f"{nom(status)} ({status.bikes_available})"
            for status in alertes.empty
        )
        print(f"Vide ou presque ({len(alertes.empty)}) {stations}")
    if alertes.full:
        stations = ", ".join(
            f"{nom(status)} ({status.docks_available} place)"
            for status in alertes.full
        )
        print(f"Pleine ou presque ({len(alertes.full)}) {stations}")
