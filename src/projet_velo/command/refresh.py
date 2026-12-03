import json
import yaml
import requests
import os
from datetime import datetime, timezone

URL = "https://media.ilevia.fr/opendata/gbfs.json"  

def refresh() :
    """
    Rafraîchit les données de l'API GBFS en téléchargeant les fichiers JSON et en les stockant dans le dossier "data".

    Paramètres:
        Aucun

    Retourne:
        Aucun
    """
 
    os.makedirs("data", exist_ok=True)                              # Création du dossier "data"
    try:
        response = requests.get(URL)                                # Récupération des données depuis l'API GBFS
    except requests.exceptions.ConnectionError:
        print("Avertissement : impossible de se connecter à l'API GBFS.")
        return
    response.raise_for_status()



    os.makedirs("data/vlille", exist_ok=True)                       # Création du dossier "data/vlille"

    # system_information.json
    URL_system_information = response.json()["data"]["en"]["feeds"][0]["url"]                   # Récupération de l'URL du flux "system_information" depuis les données JSON
    response_system_information = requests.get(URL_system_information)                          # Récupération des données depuis l'URL du flux "system_information"
    donnees_system_information = response_system_information.json()                             # Conversion de la réponse en JSON
    with open("data/vlille/system_information.json", "w") as fichier:                           # Ouverture du fichier "system_information.json" en mode écriture avec encodage UTF-8
        json.dump(donnees_system_information, fichier, indent=4, ensure_ascii=False)            # Écriture des données JSON dans le fichier avec une indentation de 4 espaces et en conservant les caractères non ASCII

    # station_information.json
    URL_station_information = response.json()["data"]["en"]["feeds"][1]["url"]                  # Récupération de l'URL du flux "station_information" depuis les données JSON
    response_station_information = requests.get(URL_station_information)                        # Récupération des données depuis l'URL du flux "station_information"
    donnees_station_information = response_station_information.json()                           # Conversion de la réponse en JSON
    with open("data/vlille/station_information.json", "w") as fichier:                         # Ouverture du fichier "station_information.json" en mode écriture avec encodage UTF-8
        json.dump(donnees_station_information, fichier, indent=4, ensure_ascii=False)          # Écriture des données JSON dans le fichier avec une indentation de 4 espaces et en conservant les caractères non ASCII

    # vehicle_types.json
    URL_vehicle_types = response.json()["data"]["en"]["feeds"][2]["url"]
    response_vehicle_types = requests.get(URL_vehicle_types)
    donnees_vehicle_types = response_vehicle_types.json()
    with open("data/vlille/vehicle_types.json", "w") as fichier:
        json.dump(donnees_vehicle_types, fichier, indent=4, ensure_ascii=False)



def read_last_updated(data: dict) -> datetime:
    """Extrait la date de mise à jour d'un fichier GBFS."""
    value = data["last_updated"]
    if isinstance(value, (int, float)):          # GBFS 2.x : timestamp POSIX
        return datetime.fromtimestamp(value, tz=timezone.utc).astimezone()
    return datetime.fromisoformat(value)         # GBFS 3.0 : ISO 8601