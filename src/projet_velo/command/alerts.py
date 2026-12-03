"""Commande velo alerts."""

from projet_velo import etat, gbfs
from projet_velo.commands import avertir_si_ancien, contexte, noms_stations
from projet_velo.config import resolve


def run(args) -> None:
    """Liste les stations hors service, vides ou pleines (ou presque)."""
    config, net_dir = contexte()
    avertir_si_ancien(net_dir, config)
    noms = noms_stations(net_dir)

    # Priorité : option de la commande > config.yaml
    low_bikes = resolve(args.low_bikes, config["alerts"]["low_bikes"])
    low_docks = resolve(args.low_docks, config["alerts"]["low_docks"])

    date, statuts = gbfs.telecharger_statuts(config["network"]["gbfs_url"])
    alertes = etat.classer(statuts, low_bikes, low_docks)

    def nom(s) -> str:
        return f"{s.station_id} {noms.get(s.station_id, '?')}"

    print(f"{config['network']['name']} - alertes du {date.astimezone():%d/%m/%Y à %H:%M}")
    if not any(alertes.values()):
        print("Aucune alerte.")
        return

    hs = alertes["hors_service"]
    vides = alertes["vides"]
    pleines = alertes["pleines"]
    if hs:
        print(f"Hors service ({len(hs)}) : " + ", ".join(nom(s) for s in hs))
    if vides:
        print(f"Vide ou presque ({len(vides)}) : " + ", ".join(f"{nom(s)} ({s.bikes_available})" for s in vides))
    if pleines:
        print(f"Pleine ou presque ({len(pleines)}) : " + ", ".join(f"{nom(s)} ({s.docks_available} place)" for s in pleines))