from dataclasses import dataclass
from datetime import datetime
 

@dataclass
class Station :
    """une station du réseau"""
    def __init__(self, station_id: str, name: str, capacity: int, lat: float, lon: float):
        self.station_id = station_id
        self.name = name
        self.capacity = capacity
        self.lat = lat
        self.lon = lon

@dataclass
class StationStatus :
    """État en temps réel d'une station (vélos, places libres, service)."""
    def __init__(self, station_id: str, docks_available: int, bikes_available: int, is_installed: bool, is_renting: bool, is_returning: bool, last_reported: datetime):
        self.station_id = station_id
        self.docks_available = docks_available
        self.bikes_available = bikes_available
        self.is_installed = is_installed
        self.is_renting = is_renting
        self.is_returning = is_returning
        self.last_reported = last_reported




if __name__ == "__main__":
    test = Station("1", "Metropole Europeenne de Lille (CB)", 36, 50.641926, 3.075992)
    print(test)