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
    with open("config.yaml", "w", encoding="utf-8") as fichier:         # Ouverture du fichier "config.yaml" en mode écriture avec encodage UTF-8
        yaml.dump({"url": URL}, fichier, allow_unicode=True)            # Écriture de l'URL dans le fichier YAML avec la possibilité d'utiliser des caractères Unicode


    response = requests.get(URL, timeout=10)                            # Récupération des données depuis l'API GBFS
    response.raise_for_status()                                         # Vérification du code de statut HTTP pour s'assurer que la requête a réussi
    print(json.dumps(response.json(), ensure_ascii=False))              # Affichage des données JSON récupérées de l'API GBFS dans la console avec une indentation de 2 espaces et en conservant les caractères non ASCII

    # Ecriture des données dans un fichier JSON
    os.makedirs("data", exist_ok=True)                                  # Création du dossier "data" s'il n'existe pas déjà
    donnees = response.json()
    with open("data/gbfs.json", "w", encoding="utf-8") as fichier:      # Ouverture du fichier "gbfs.json" en mode écriture avec encodage UTF-8
        json.dump(donnees, fichier, indent=4, ensure_ascii=False)       # Écriture des données JSON dans le fichier avec une indentation de 4 espaces et en conservant les caractères non ASCII


if __name__ == "__main__":
    init()