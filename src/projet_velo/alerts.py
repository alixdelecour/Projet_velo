from dataclasses import dataclass, field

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
