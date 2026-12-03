from dataclasses import dataclass
from datetime import datetime
 

@dataclass
class Station :
    """une station du réseau"""

    station_id: str
    name: str
    capacity: int
    lat: float
    lon: float

@dataclass
class StationStatus :
    """État en temps réel d'une station (vélos, places libres, service)."""
    station_id: str
    docks_available: int
    bikes_available: int
    is_installed: bool
    is_renting: bool
    is_returning: bool
    last_reported: datetime 




@dataclass
class Snapshot:
    """Relevé : l'état de toutes les stations à un instant donné."""

    timestamp: datetime
    statuses: list[StationStatus]


@dataclass
class Period:
    """Période : suite de relevés enregistrés sans interruption."""

    number: int
    start: datetime
    end: datetime
    n_snapshots: int