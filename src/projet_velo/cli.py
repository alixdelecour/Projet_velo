"""Point d'entrée de la commande."""

import argparse
import sys

from projet_velo import gbfs
from projet_velo.command import alerts, favorites, refresh, status
from projet_velo.errors import VeloError


def main() -> None:
    """Lit la commande tapée par l'utilisateur et l'exécute."""
    parser = argparse.ArgumentParser(prog="velo", description="Outil V'Lille")
    sous_commandes = parser.add_subparsers(dest="command", required=True)

    # velo init [--force]
    commande_init = sous_commandes.add_parser("init", help="prépare l'outil")
    commande_init.add_argument(
        "--force",
        help="force l'initialisation même si le dossier data existe déjà",
        action="store_true",
    )

    # velo status et velo refresh : pas d'option
    sous_commandes.add_parser("status", help="état du réseau")
    sous_commandes.add_parser("refresh", help="met à jour les stations")

    # velo favorites [add ID | remove ID | supprimer ID | clear]
    commande_fav = sous_commandes.add_parser("favorites", help="gère vos stations préférées")
    actions = commande_fav.add_subparsers(dest="action")  # facultatif : sans action = afficher
    ajouter = actions.add_parser("add", help="ajoute une station")
    ajouter.add_argument("station_id")
    retirer = actions.add_parser("remove", help="retire une station")
    retirer.add_argument("station_id")
    supprimer_fav = actions.add_parser("supprimer", help="supprime une station favorite")
    supprimer_fav.add_argument("station_id")
    actions.add_parser("clear", help="supprime toutes les stations favorites")

    # velo alerts [--low-bikes N] [--low-docks N]
    commande_alerts = sous_commandes.add_parser("alerts", help="signale les stations problématiques")
    commande_alerts.add_argument("--low-bikes", type=int, help="seuil de vélos")
    commande_alerts.add_argument("--low-docks", type=int, help="seuil de places libres")

    args = parser.parse_args()

    try:
        if args.command == "init":
            gbfs.init(force=args.force)
        elif args.command == "status":
            status.run(args)
        elif args.command == "refresh":
            refresh.run(args)
        elif args.command == "alerts":
            alerts.run(args)
        elif args.command == "favorites":
            favorites.run(args)
    except VeloError as erreur:
        # Message clair, sans trace, et code de sortie non nul (exigé par le sujet).
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)