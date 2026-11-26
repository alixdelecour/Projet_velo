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




if __name__ == "__main__":
    test = Station("1", "Metropole Europeenne de Lille (CB)", 36, 50.641926, 3.075992)
    print(test)