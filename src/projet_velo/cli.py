"""Point d'entrée de la commande."""

import argparse
import sys

from projet_velo import gbfs
from projet_velo.command import status
from projet_velo.errors import VeloError
from projet_velo.command import refresh
from projet_velo.command import alerts
from projet_velo.command import favorites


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
    sous_commandes.add_parser("status", help="état du réseau")

    args = parser.parse_args()

    try:
        if args.command == "init":
            gbfs.init(force=args.force)
        elif args.command == "status":
            status.run(args)
        elif args.command == "refresh":
            refresh.refresh()
        elif args.command == "alerts":
            alerts.run(args)
        elif args.command == "favorites":
            favorites.run(args)
        else:
            print(f"Commande : {args.command}")
    except VeloError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)