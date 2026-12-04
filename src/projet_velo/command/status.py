"""Commande velo status."""

from datetime import datetime

from projet_velo import gbfs
from projet_velo.command import avertir_si_ancien, contexte


def run(args) -> None:
    """Affiche le résumé de l'état du réseau en temps réel."""
    config, net_dir = contexte()
    avertir_si_ancien(net_dir, config)

    donnees = gbfs.telecharger_flux("station_status")
    statuts = gbfs.lire_etats(donnees)
    date = datetime.fromtimestamp(donnees["last_updated"]).astimezone()
    total = len(statuts)
    en_service = sum(
        s.is_installed and s.is_renting and s.is_returning for s in statuts
    )
    hors_service = total - en_service
    vides = sum(s.bikes_available == 0 for s in statuts)
    pleines = sum(s.docks_available == 0 for s in statuts)
    velos = sum(s.bikes_available for s in statuts)
    places = sum(s.docks_available for s in statuts)
    capacite = velos + places
    taux = round(100 * velos / capacite) if capacite else 0

    print(f"{config['network']['name']} - données du {date.astimezone():%d/%m/%Y à %H:%M}")
    print(f"Stations   en service {en_service} / {total}   hors service {hors_service}")
    print(f"           vides {vides}   pleines {pleines}")
    print(f"Vélos      disponibles {velos}   places libres {places}")
    print(f"           taux de remplissage {taux} %")


