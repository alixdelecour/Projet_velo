"""Point d'entrée de la commande."""

import argparse
import sys

from projet_velo import gbfs
from projet_velo.command import alerts
from projet_velo.command import status
from projet_velo.command import station
from projet_velo.command import collect
from projet_velo.command import dashboard
from projet_velo.command import history
from projet_velo.command import refresh
from projet_velo.command import query
from projet_velo.command import favorites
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
    commande_station = sous_commandes.add_parser("station", help="gestion des stations")
    sous_commandes_station = commande_station.add_subparsers(
        dest="station_command", required=True
    )
    sous_commandes_station.add_parser("list", help="affiche toutes les stations")
    commande_search = sous_commandes_station.add_parser(
        "search", help="recherche une station par son nom"
    )
    commande_search.add_argument("texte", help="texte à rechercher")
    sous_commandes.add_parser("refresh", help="actualise les données des stations")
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
    commande_alerts = sous_commandes.add_parser("alerts", help="alertes des stations")
    commande_alerts.add_argument(
        "--lowbikes",
        dest="low_bikes",
        type=int,
        default=None,
        help="seuil de vélos disponibles",
    )
    commande_alerts.add_argument(
        "--low-docks",
        type=int,
        default=None,
        help="seuil de places libres",
    )

    commande_history = sous_commandes.add_parser("history", help="périodes et relevés enregistrés")
    commande_history.add_argument("--from", dest="date_from", help="date de début AAAA-MM-JJ")
    commande_history.add_argument("--to", dest="date_to", help="date de fin AAAA-MM-JJ")

    commande_dashboard = sous_commandes.add_parser(
        "dashboard", help="tableau de bord temps réel du réseau"
    )
    commande_dashboard.add_argument(
        "--refresh",
        dest="intervalle",
        type=int,
        default=None,
        metavar="SECONDES",
        help="intervalle d'actualisation (minimum 60 secondes)",
    )



    commande_query = sous_commandes.add_parser("query", help="analyse l'historique enregistré")
    commande_query.add_argument(
        "--metric", nargs="+", required=True,
        choices=["avg_bikes", "avg_docks", "empty_rate", "full_rate"],
        help="une ou plusieurs métriques",
    )
    commande_query.add_argument("--date", help="un jour AAAA-MM-JJ")
    commande_query.add_argument("--from", dest="date_from", help='début : AAAA-MM-JJ ou "AAAA-MM-JJ HH:MM"')
    commande_query.add_argument("--to", dest="date_to", help='fin : AAAA-MM-JJ ou "AAAA-MM-JJ HH:MM"')
    commande_query.add_argument("--period", nargs="+", type=int, help="numéros de périodes (voir velo history)")
    commande_query.add_argument("--days", nargs="+", help="weekdays, weekend, ou des jours (lundi mardi…)")
    commande_query.add_argument("--hours", help="plage horaire, par exemple 7-9")
    commande_query.add_argument("--station", help="identifiant d'une station")
    commande_query.add_argument("--by", choices=["station", "hour", "weekday", "day"], help="regroupement")
    commande_query.add_argument("--top", type=int, help="n'affiche que les N premiers résultats")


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
        elif args.command == "station":
            if args.station_command == "list":
                station.commande_station_list()
            elif args.station_command == "search":
                station.commande_station_search(args.texte)
        elif args.command == "collect":
            collect.run(args)
        elif args.command == "refresh":
            refresh.run()
        elif args.command == "query":
            query.run(args)
        elif args.command == "dashboard":
            dashboard.run(args)
        elif args.command == "favorites":
            favorites.run(args)
        else:
            print(f"Commande : {args.command}")
    except VeloError as erreur:
        # Message clair, sans trace, et code de sortie non nul (exigé par le sujet).
        print(f"Erreur : {erreur}", file=sys.stderr)
        sys.exit(1)