import json
import logging
from datetime import datetime
from pathlib import Path

import requests

from projet_velo.config import CONFIG_PATH, load_config, write_default_config
from projet_velo.errors import NetworkError
from projet_velo.models import Station, StationStatus

URL = "https://media.ilevia.fr/opendata/gbfs.json"  # URL de l'API GBFS
logger = logging.getLogger(__name__)


def init(force: bool = False):
    """
    Prépare l'outil :
    configuration de config.yaml,
    dossier de données avec les fichiers de données en json,
    premiers téléchargements des données depuis l'API GBFS.

    Paramètres:
        force: réinitialise les fichiers même si le dossier data existe déjà.

    Retourne:
        Aucun
    """

    configuration_creee = write_default_config(force=force)
    config = load_config()
    data_dir = Path(config["data"]["folder"])

    if data_dir.exists() and not force:
        if configuration_creee:
            logger.info("Configuration créée : %s", CONFIG_PATH)
        logger.info(
            "Les données existent déjà. Utilisez l'option --force pour forcer l'initialisation."
        )
        return

    data_dir.mkdir(parents=True, exist_ok=True)
    try:
        response = requests.get(URL)  # Récupération des données depuis l'API GBFS
    except requests.exceptions.ConnectionError:
        logger.warning("Impossible de se connecter à l'API GBFS.")
        return
    response.raise_for_status()  # Lève une exception si le serveur renvoie un statut HTTP d'erreur (4xx/5xx) ; sinon, l'exécution continue.

    # Ecriture des données dans un fichier JSON
    donnees = response.json()
    with open(data_dir / "gbfs.json", "w",
              encoding="utf-8") as fichier:  # Ouverture du fichier "gbfs.json" en mode écriture avec encodage UTF-8
        json.dump(donnees, fichier, indent=4,
                  ensure_ascii=False)  # Écriture des données JSON dans le fichier avec une indentation de 4 espaces et en conservant les caractères non ASCII

    # Téléchargement des fishiers qui ne changent pas souvent
    net_dir = data_dir / "vlille"
    net_dir.mkdir(parents=True, exist_ok=True)

    # station_information.json
    donnees_station_information = telecharger_flux("station_information")                          # Utilisation de la fonction telecharger_flux pour récupérer les données du flux "station_information"
    with open(net_dir / "station_information.json", "w", encoding="utf-8") as fichier:
        json.dump(donnees_station_information, fichier, indent=4, ensure_ascii=False)

    # system_information.json
    donnees_system_information = telecharger_flux("system_information")                            # Utilisation de la fonction telecharger_flux pour récupérer les données du flux "system_information"
    with open(net_dir / "system_information.json", "w", encoding="utf-8") as fichier:
        json.dump(donnees_system_information, fichier, indent=4, ensure_ascii=False)

    # vehicle_types.json
    donnees_vehicle_types = telecharger_flux("vehicle_types")                                     # Utilisation de la fonction telecharger_flux pour récupérer les données du flux "vehicle_types"
    with open(net_dir / "vehicle_types.json", "w", encoding="utf-8") as fichier:
        json.dump(donnees_vehicle_types, fichier, indent=4, ensure_ascii=False)

    logger.info("Configuration créée : %s", CONFIG_PATH)
    logger.info(
        "Dossier de données '%s' créé avec les fichiers JSON téléchargés depuis l'API GBFS.",
        data_dir,
    )


def lire_stations(donnees: dict) -> list[Station]:
    """Transforme le JSON de station_information en liste de Station."""
    stations = []
    for element in donnees["data"]["stations"]:
        station = Station(
            station_id=element["station_id"],
            name=element["name"],
            capacity=element["capacity"],
            lat=element["lat"],
            lon=element["lon"],
        )
        stations.append(station)
    return stations

def lire_etats(donnees: dict) -> list[StationStatus]:
    """Transforme le JSON de station_status en liste de StationStatus."""
    etats = []
    for element in donnees["data"]["stations"]:
        etat = StationStatus(
            station_id=element["station_id"],
            bikes_available=element["num_bikes_available"],
            docks_available=element["num_docks_available"],
            is_installed=element["is_installed"],
            is_renting=element["is_renting"],
            is_returning=element["is_returning"],
            last_reported=datetime.fromtimestamp(element["last_reported"]).astimezone(),
        )
        etats.append(etat)
    return etats

def telecharger_flux(nom_flux: str) -> dict:
    """Télécharge un flux GBFS en le cherchant par son nom dans gbfs.json.

    Paramètres:
        nom_flux: nom du flux, par exemple "station_status" ou "station_information".

    Retourne:
        Le JSON du flux sous forme de dictionnaire.
    """
    try:
        reponse = requests.get(URL, timeout=10)
        reponse.raise_for_status()
        sommaire = reponse.json()

        url_flux = None
        for flux in sommaire["data"]["en"]["feeds"]:
            if flux["name"] == nom_flux:
                url_flux = flux["url"]
        if url_flux is None:
            raise NetworkError(f"Le flux {nom_flux} est introuvable dans gbfs.json.")
        reponse_flux = requests.get(url_flux, timeout=10)
        reponse_flux.raise_for_status()
        return reponse_flux.json()

    except requests.RequestException as erreur:
        raise NetworkError(f"Impossible de télécharger {nom_flux} : {erreur}") from erreur


if __name__ == "__main__":
    from projet_velo.logging_config import configurer_journalisation

    configurer_journalisation()
    # init()

    donnees = telecharger_flux("station_information")
    stations = lire_stations(donnees)
    logger.info("%d stations lues", len(stations))
    logger.debug("Première station : %s", stations[0])

    donnees_status = telecharger_flux("station_status")
    etats = lire_etats(donnees_status)
    logger.info("%d états de station lus", len(etats))
    logger.debug("Premier état : %s", etats[0])