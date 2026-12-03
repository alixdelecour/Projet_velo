"""Commande velo status."""

from projet_velo import gbfs
from projet_velo.command import avertir_si_ancien, contexte


def run(args) -> None:
    """Affiche le résumé de l'état du réseau en temps réel."""
    config, net_dir = contexte()
    avertir_si_ancien(net_dir, config)

    date, statuts = gbfs.telecharger_statuts(config["network"]["gbfs_url"])
    donnees = gbfs.telecharger_flux("station_status")
    r = gbfs.lire_etats(donnees)

    print(f"{config['network']['name']} - données du {date.astimezone():%d/%m/%Y à %H:%M}")
    print(f"Stations   en service {r['en_service']} / {r['total']}   hors service {r['hors_service']}")
    print(f"           vides {r['vides']}   pleines {r['pleines']}")
    print(f"Vélos      disponibles {r['velos']}   places libres {r['places']}")
    print(f"           taux de remplissage {r['taux']} %")


