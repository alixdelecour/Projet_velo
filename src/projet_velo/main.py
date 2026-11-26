import json
import yaml
import requests
import os

URL = "https://media.ilevia.fr/opendata/gbfs.json"          # URL de l'API GBFS


def init() :
    """
    Prépare l'outil : configuration, dossier de données, premiers téléchargements

    Paramètres:
        Aucun

    Retourne:
        Aucun
    """
    with open("config.yaml", "w") as fichier:                       # Ouverture du fichier "config.yaml" en mode écriture avec encodage UTF-8
        yaml.dump({"url": URL}, fichier)                            # Écriture de l'URL dans le fichier YAML avec la possibilité d'utiliser des caractères Unicode


    os.makedirs("data", exist_ok=True)                              # Création du dossier "data"
    try:
        response = requests.get(URL)                                # Récupération des données depuis l'API GBFS
    except requests.exceptions.ConnectionError:
        print("Avertissement : impossible de se connecter à l'API GBFS.")
        return
    response.raise_for_status()                                     # Lève une exception si le serveur renvoie un statut HTTP d'erreur (4xx/5xx) ; sinon, l'exécution continue.

    # Ecriture des données dans un fichier JSON
    donnees = response.json()
    with open("data/gbfs.json", "w") as fichier:                    # Ouverture du fichier "gbfs.json" en mode écriture avec encodage UTF-8
        json.dump(donnees, fichier, indent=4, ensure_ascii=False)   # Écriture des données JSON dans le fichier avec une indentation de 4 espaces et en conservant les caractères non ASCII


if __name__ == "__main__":
    init()