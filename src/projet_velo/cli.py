"""Point d'entrée de la commande."""

import argparse
import sys

from projet_velo import gbfs
from projet_velo.command import status
from projet_velo.command import station
from projet_velo.command import collect
from projet_velo.errors import VeloError



def main() -> None:
    """Lit la commande tapée par l'utilisateur et l'exécute."""
    parser = argparse.ArgumentParser(prog="velo", description="Outil V'Lille")
    sous_commandes = parser.add_subparsers(dest="command", required=True)

    commande_init = sous_commandes.add_parser("init", help="prépare l'outil")
    commande_init.add_argument(
        "--force",
        help="force l'initialisation même si le dossier data existe déjà",
        action="store_true",
    )
    commande_station = sous_commandes.add_parser("station", help="gestion des stations")
    sous_commandes_station = commande_station.add_subparsers(
        dest="station_command", required=True
    )
    sous_commandes_station.add_parser("list", help="affiche toutes les stations")
    commande_search = sous_commandes_station.add_parser(
        "search", help="recherche une station par son nom"
    )
    commande_search.add_argument("texte", help="texte à rechercher")
    sous_commandes.add_parser("status", help="état du réseau")
    
    commande_collect = sous_commandes.add_parser(
        "collect", help="enregistre l'état du réseau à intervalle régulier"
    )
    commande_collect.add_argument(
        "--interval", type=int, help="secondes entre deux relevés (minimum 60)"
    )
    arret = commande_collect.add_mutually_exclusive_group()
    arret.add_argument("--duration", help="arrêt après une durée, par exemple 3h")
    arret.add_argument("--until", help='arrêt à une date, format "AAAA-MM-JJ HH:MM"')
    arret.add_argument("--once", action="store_true", help="un seul relevé, puis arrêt")

    args = parser.parse_args()

    try:
        if args.command == "init":
            gbfs.init(force=args.force)
        elif args.command == "status":
            status.run(args)
        elif args.command == "station":
            if args.station_command == "list":
                station.commande_station_list()
            elif args.station_command == "search":
                station.commande_station_search(args.texte)
        elif args.command == "collect":
            collect.run(args)
        else:
            print(f"Commande : {args.command}")
    except VeloError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)