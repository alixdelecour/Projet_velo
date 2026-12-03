"""Commande velo refresh."""

from datetime import datetime

from projet_velo import gbfs, storage
from projet_velo.commands import contexte


def run(args) -> None:
    """Retélécharge les 3 fichiers qui changent rarement."""
    config, net_dir = contexte()
    fichiers = gbfs.telecharger_fichiers_rares(config["network"]["gbfs_url"])
    storage.save_rare_feeds(net_dir, fichiers)

    stations = gbfs.lire_stations(fichiers["station_information"])
    print(f"Mise à jour du {datetime.now():%d/%m/%Y à %H:%M}")
    print(f"{config['network']['name']} : {len(stations)} stations")