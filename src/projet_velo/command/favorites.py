"""Commande velo favorites."""

from projet_velo import etat, gbfs, storage
from projet_velo.commands import contexte, noms_stations
from projet_velo.errors import UsageError

MAX_FAVORIS = 10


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
        print(f"Ajouté : {noms[args.station_id]}")

    elif args.action == "remove":
        if args.station_id not in favoris:
            raise UsageError("Cette station n'est pas dans les favoris.")
        favoris.remove(args.station_id)
        storage.save_favorites(net_dir, favoris)
        print("Retiré.")

    else:  # velo favorites tout seul : afficher l'état des favoris
        if not favoris:
            print("Aucun favori. Ajoutez-en avec : velo favorites add <id>")
            return
        _, statuts = gbfs.telecharger_statuts(config["network"]["gbfs_url"])
        par_id = {s.station_id: s for s in statuts}
        print(f"{'ID':<6}{'Station':<40}{'Vélos':>6}{'Places':>8}")
        for station_id in favoris:
            s = par_id.get(station_id)
            if s is None:
                print(f"{station_id:<6}{noms.get(station_id, '?'):<40}  (pas de données)")
                continue
            texte = etat.etat(s, config["alerts"]["low_bikes"], config["alerts"]["low_docks"])
            print(f"{station_id:<6}{noms[station_id]:<40}{s.bikes_available:>6}{s.docks_available:>8}  {texte}")