"""Point d'entrée de la commande."""

import argparse


def main() -> None:
    """Lit la commande tapée par l'utilisateur et l'exécute."""
    # On crée l'analyseur : c'est lui qui lit ce qu'on tape dans le terminal.
    parser = argparse.ArgumentParser(prog="velo", description="Outil V'Lille")

    # On prévoit des sous-commandes (velo init, velo status...).
    # Le nom choisi sera stocké dans args.command.
    sous_commandes = parser.add_subparsers(dest="command", required=True)

    # On déclare chaque commande avec une courte aide.
    sous_commandes.add_parser("init", help="prépare l'outil")
    sous_commandes.add_parser("status", help="état du réseau")

    # On lit ce que l'utilisateur a tapé.
    args = parser.parse_args()

    # Pour l'instant, on affiche seulement la commande reçue.
    print(f"Commande : {args.command}")

    import sys

    from projet_velo.errors import VeloError

    try:
        print(f"Commande : {args.command}")  # plus tard : la vraie commande
    except VeloError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)