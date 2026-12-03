from dataclasses import dataclass, field
from .models import Station, StationStatus

@dataclass
class Alert:
    station: Station
    status: StationStatus
    message: str


from dataclasses import dataclass, field
from .models import Station, StationStatus

@dataclass
class Alerts:
    """Stations en alerte, classées par type."""
    out_of_service: list[tuple[Station, StationStatus]] = field(default_factory=list)
    empty: list[tuple[Station, StationStatus]] = field(default_factory=list)
    full: list[tuple[Station, StationStatus]] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.out_of_service or self.empty or self.full)


def is_out_of_service(s: StationStatus) -> bool:
    """Hors service : non installée, ou location/retour impossible."""
    return not (s.is_installed and s.is_renting and s.is_returning)


def compute_alerts(
    stations: dict[str, Station],
    statuses: list[StationStatus],
    low_bikes: int,
    low_docks: int,
) -> Alerts:
    """Classe les stations en alertes (une station n'apparaît qu'une fois)."""
    alerts = Alerts()
    for st in statuses:
        station = stations.get(st.station_id)
        if station is None:          # station inconnue : à journaliser (logging.warning)
            continue
        item = (station, st)
        if is_out_of_service(st):
            alerts.out_of_service.append(item)
        elif st.bikes <= low_bikes:  # une station hors service n'est jamais "vide"
            alerts.empty.append(item)
        elif st.docks <= low_docks:  # pareil    pour "pleine"
            alerts.full.append(item)
    for lst in (alerts.out_of_service, alerts.empty, alerts.full):
        lst.sort(key=lambda it: int(it[0].station_id) if it[0].station_id.isdigit() else it[0].station_id)
    return alerts




