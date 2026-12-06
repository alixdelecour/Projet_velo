"""Commande velo favorites."""

import logging

from projet_velo import gbfs, storage
from projet_velo.command import contexte, noms_stations
from projet_velo.errors import UsageError

MAX_FAVORIS = 10
logger = logging.getLogger(__name__)


def etat_station(s, low_bikes: int, low_docks: int) -> str:
    """Texte court décrivant l'état d'une station ('' si tout va bien)."""
    if not (s.is_installed and s.is_renting and s.is_returning):
        return "hors service"
    if s.bikes_available <= low_bikes:
        return "vide"
    if s.docks_available <= low_docks:
        return "pleine"
    return ""


def run(args) -> None:
    """Affiche, ajoute ou retire des stations favorites."""
    config, net_dir = contexte()
    favoris = storage.load_favorites(net_dir)
    noms = noms_stations(net_dir)

    if args.action == "add":
        if args.station_id not in noms:
            raise UsageError(f"Station inconnue : {args.station_id}")
        if args.station_id in favoris:
            raise UsageError("Cette station est déjà dans les favoris.")
        if len(favoris) >= MAX_FAVORIS:
            raise UsageError("Liste pleine (10 maximum) : retirez d'abord un favori.")
        favoris.append(args.station_id)
        storage.save_favorites(net_dir, favoris)
        logger.info("Ajouté : %s", noms[args.station_id])

    elif args.action in ("remove", "supprimer"):
        if args.station_id not in favoris:
            raise UsageError("Cette station n'est pas dans les favoris.")
        favoris.remove(args.station_id)
        storage.save_favorites(net_dir, favoris)
        logger.info("Retiré : %s", noms.get(args.station_id, args.station_id))

    elif args.action == "clear":
        if not favoris:
            logger.info("La liste des favoris est déjà vide.")
            return
        storage.save_favorites(net_dir, [])
        logger.info("Tous les favoris ont été supprimés.")

    else:  # velo favorites tout seul : afficher l'état des favoris
        if not favoris:
            logger.info("Aucun favori. Ajoutez-en avec : velo favorites add <id>")
            return
        donnees_status = gbfs.telecharger_flux("station_status")
        statuts = gbfs.lire_etats(donnees_status)
        par_id = {s.station_id: s for s in statuts}
        low_bikes = config["alerts"]["low_bikes"]
        low_docks = config["alerts"]["low_docks"]

        lignes = [f"{'ID':<6}{'Station':<40}{'Vélos':>6}{'Places':>8}"]
        for station_id in favoris:
            s = par_id.get(station_id)
            if s is None:
                lignes.append(
                    f"{station_id:<6}{noms.get(station_id, '?'):<40}  (pas de données)"
                )
                continue
            texte = etat_station(s, low_bikes, low_docks)
            lignes.append(
                f"{station_id:<6}{noms[station_id]:<40}{s.bikes_available:>6}"
                f"{s.docks_available:>8}  {texte}"
            )
        logger.info("%s", "\n".join(lignes))






