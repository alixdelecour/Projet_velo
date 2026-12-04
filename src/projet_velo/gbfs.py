import json
import os
from datetime import datetime
<<<<<<< HEAD
from pathlib import Path
=======
>>>>>>> origin/main

import requests
import yaml

<<<<<<< HEAD
from projet_velo.config import CONFIG_PATH, DEFAULTS, load_config, write_default_config
=======
from projet_velo.config import DEFAULTS
>>>>>>> origin/main
from projet_velo.errors import NetworkError
from projet_velo.models import Station, StationStatus

URL = "https://media.ilevia.fr/opendata/gbfs.json"  # URL de l'API GBFS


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
            print(f"Configuration créée : {CONFIG_PATH}")
        print("Les données existent déjà. Utilisez l'option --force pour forcer l'initialisation.")
        return

    data_dir.mkdir(parents=True, exist_ok=True)
    try:
        response = requests.get(URL)  # Récupération des données depuis l'API GBFS
    except requests.exceptions.ConnectionError:
        print("Avertissement : impossible de se connecter à l'API GBFS.")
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
<<<<<<< HEAD
    URL_station_information = response.json()["data"]["en"]["feeds"][0][
        "url"]  # Récupération de l'URL du flux "station_information" depuis les données JSON
    response_station_information = requests.get(
        URL_station_information)  # Récupération des données depuis l'URL du flux "station_information"
    donnees_station_information = response_station_information.json()  # Conversion de la réponse en JSON
    with open(net_dir / "station_information.json", "w",
              encoding="utf-8") as fichier:  # Ouverture du fichier "station_information.json" en mode écriture avec encodage UTF-8
        json.dump(donnees_station_information, fichier, indent=4, ensure_ascii=False)

    # system_information.json
    URL_system_information = response.json()["data"]["en"]["feeds"][1][
        "url"]  # Récupération de l'URL du flux "system_information" depuis les données JSON
    response_system_information = requests.get(
        URL_system_information)  # Récupération des données depuis l'URL du flux "system_information"
    donnees_system_information = response_system_information.json()  # Conversion de la réponse en JSON
    with open(net_dir / "system_information.json", "w",
              encoding="utf-8") as fichier:  # Ouverture du fichier "system_information.json" en mode écriture avec encodage UTF-8
        json.dump(donnees_system_information, fichier, indent=4,
                  ensure_ascii=False)  # Écriture des données JSON dans le fichier avec une indentation de 4 espaces et en conservant les caractères non ASCII

    # vehicle_types.json
    URL_vehicle_types = response.json()["data"]["en"]["feeds"][3]["url"]
    response_vehicle_types = requests.get(URL_vehicle_types)
    donnees_vehicle_types = response_vehicle_types.json()
    with open(net_dir / "vehicle_types.json", "w", encoding="utf-8") as fichier:
=======
    donnees_station_information = telecharger_flux("station_information")                          # Utilisation de la fonction telecharger_flux pour récupérer les données du flux "station_information"
    with open("data/vlille/station_information.json", "w", encoding="utf-8") as fichier:       # Ouverture du fichier "station_information.json" en mode écriture avec encodage UTF-8
        json.dump(donnees_station_information, fichier, indent=4, ensure_ascii=False)

    # system_information.json
    donnees_system_information = telecharger_flux("system_information")                            # Utilisation de la fonction telecharger_flux pour récupérer les données du flux "system_information"
    with open("data/vlille/system_information.json", "w", encoding="utf-8") as fichier:         # Ouverture du fichier "system_information.json" en mode écriture avec encodage UTF-8
        json.dump(donnees_system_information, fichier, indent=4, ensure_ascii=False)            # Écriture des données JSON dans le fichier avec une indentation de 4 espaces et en conservant les caractères non ASCII

    # vehicle_types.json
    donnees_vehicle_types = telecharger_flux("vehicle_types")                                     # Utilisation de la fonction telecharger_flux pour récupérer les données du flux "vehicle_types"
    with open("data/vlille/vehicle_types.json", "w", encoding="utf-8") as fichier:
>>>>>>> origin/main
        json.dump(donnees_vehicle_types, fichier, indent=4, ensure_ascii=False)

    print(f"Configuration créée : {CONFIG_PATH}")
    print(f"Dossier de données '{data_dir}' créé avec les fichiers JSON téléchargés depuis l'API GBFS.")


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

<<<<<<< HEAD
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


=======
>>>>>>> origin/main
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
<<<<<<< HEAD

=======
        
>>>>>>> origin/main
        reponse_flux = requests.get(url_flux, timeout=10)
        reponse_flux.raise_for_status()
        return reponse_flux.json()

    except requests.RequestException as erreur:
        raise NetworkError(f"Impossible de télécharger {nom_flux} : {erreur}") from erreur
<<<<<<< HEAD


=======
    
>>>>>>> origin/main
if __name__ == "__main__":
    # init()

    donnees = telecharger_flux("station_information")
    stations = lire_stations(donnees)
    print(len(stations))
    print(stations[0])

    donnees_status = telecharger_flux("station_status")
    etats = lire_etats(donnees_status)
    print(len(etats))
    print(etats[0])