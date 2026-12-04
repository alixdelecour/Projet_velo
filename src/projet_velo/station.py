import json
import re
import unicodedata

from projet_velo.errors import VeloError
from projet_velo.gbfs import lire_stations
from projet_velo.models import Station

FICHIER_STATIONS = "data/vlille/station_information.json"


def charger_stations(fichier: str) -> list[Station]:
    """Charge les stations depuis un fichier JSON.

    Paramètres:
        fichier: chemin vers le fichier JSON contenant les données des stations.

    Retourne:
        Une liste d'objets Station.
    """
    try:
        with open(fichier, "r", encoding="utf-8") as f:
            donnees = json.load(f)
    except FileNotFoundError:
        raise VeloError(f"Le fichier {fichier} est introuvable. Lancez 'velo init'.")
    except json.JSONDecodeError as e:
        raise VeloError(f"Erreur lors de la lecture du fichier {fichier} : {e}")
    return lire_stations(donnees)


def sans_accents(texte: str) -> str:
    """Enlève les accents d'un texte (par exemple « République » devient « Republique »)."""
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


def rechercher_stations(stations: list[Station], texte: str) -> list[Station]:
    """Renvoie les stations dont le nom contient le texte.

    La recherche est partielle, insensible à la casse et aux accents.

    Paramètres:
        stations: liste des stations du réseau.
        texte: texte recherché, tapé par l'utilisateur.

    Retourne:
        La liste des stations correspondantes.
    """
    motif = re.compile(re.escape(sans_accents(texte)), re.IGNORECASE)
    return [station for station in stations if motif.search(sans_accents(station.name))]


def afficher_stations(stations: list[Station]) -> None:
    """Affiche une liste de stations sous forme de tableau (ID, nom)."""
    if not stations:
        print("Aucune station trouvée.")
        return
    print(f"{'ID':>4}   Station")
    for station in stations:
        print(f"{station.station_id:>4}   {station.name}")


def commande_station_list() -> None:
    """velo station list : affiche toutes les stations du réseau."""
    afficher_stations(charger_stations(FICHIER_STATIONS))


def commande_station_search(texte: str) -> None:
    """velo station search <texte> : affiche les stations dont le nom ressemble au texte."""
    stations = charger_stations(FICHIER_STATIONS)
    afficher_stations(rechercher_stations(stations, texte))


if __name__ == "__main__":
    commande_station_search("rep")