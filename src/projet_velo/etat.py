"""États d'une station et calculs sur le réseau (aucun affichage ici).

Définitions (à justifier dans le README) :
- hors service : un des champs is_installed, is_renting, is_returning est faux ;
- vide ou presque vide : en service et vélos <= seuil low_bikes ;
- pleine ou presque pleine : en service et places libres <= seuil low_docks.
"""

from projet_velo.models import StationStatus


def est_hors_service(s: StationStatus) -> bool:
    """Vrai si la station est hors service."""
    return not (s.is_installed and s.is_renting and s.is_returning)


def est_vide(s: StationStatus, low_bikes: int) -> bool:
    """Vrai si la station est en service et vide ou presque vide."""
    return not est_hors_service(s) and s.bikes_available <= low_bikes


def est_pleine(s: StationStatus, low_docks: int) -> bool:
    """Vrai si la station est en service et pleine ou presque pleine."""
    return not est_hors_service(s) and s.docks_available <= low_docks


def lire_etat(statuts: list[StationStatus], config: dict) -> dict:
    """Lit l'état du réseau : chiffres du résumé, avec les seuils pris dans la config."""
    low_bikes = config["alerts"]["low_bikes"]
    low_docks = config["alerts"]["low_docks"]

    en_service = [s for s in statuts if not est_hors_service(s)]
    velos = sum(s.bikes_available for s in en_service)
    places = sum(s.docks_available for s in en_service)
    total = velos + places

    return {
        "total": len(statuts),
        "en_service": len(en_service),
        "hors_service": len(statuts) - len(en_service),
        "vides": sum(1 for s in statuts if est_vide(s, low_bikes)),
        "pleines": sum(1 for s in statuts if est_pleine(s, low_docks)),
        "velos": velos,
        "places": places,
        "taux": round(100 * velos / total) if total else 0,
    }


def etat(s: StationStatus, low_bikes: int, low_docks: int) -> str:
    """Texte court décrivant l'état d'une station ('' si tout va bien)."""
    if est_hors_service(s):
        return "hors service"
    if est_vide(s, low_bikes):
        return "vide"
    if est_pleine(s, low_docks):
        return "pleine"
    return ""


def classer(statuts: list[StationStatus], low_bikes: int, low_docks: int) -> dict:
    """Range les stations par type d'alerte (une station n'est jamais en double)."""
    return {
        "hors_service": [s for s in statuts if est_hors_service(s)],
        "vides": [s for s in statuts if est_vide(s, low_bikes)],
        "pleines": [s for s in statuts if est_pleine(s, low_docks) and not est_vide(s, low_bikes)],
    }