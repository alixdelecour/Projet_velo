"""Commande velo status."""

import logging
from dataclasses import dataclass
from datetime import datetime

from projet_velo import gbfs
from projet_velo.command import avertir_si_ancien, contexte
from projet_velo.models import StationStatus

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StatistiquesReseau:
    total: int
    en_service: int
    hors_service: int
    vides: int
    pleines: int
    velos: int
    places_libres: int
    taux_remplissage: int


def calculer_statistiques(statuts: list[StationStatus]) -> StatistiquesReseau:
    """Calcule les statistiques globales à partir des états des stations."""
    total = len(statuts)
    en_service = sum(
        statut.is_installed and statut.is_renting and statut.is_returning
        for statut in statuts
    )
    velos = sum(statut.bikes_available for statut in statuts)
    places_libres = sum(statut.docks_available for statut in statuts)
    capacite = velos + places_libres
    return StatistiquesReseau(
        total=total,
        en_service=en_service,
        hors_service=total - en_service,
        vides=sum(statut.bikes_available == 0 for statut in statuts),
        pleines=sum(statut.docks_available == 0 for statut in statuts),
        velos=velos,
        places_libres=places_libres,
        taux_remplissage=round(100 * velos / capacite) if capacite else 0,
    )


def run(args) -> None:
    """Affiche le résumé de l'état du réseau en temps réel."""
    config, net_dir = contexte()
    avertir_si_ancien(net_dir, config)

    donnees = gbfs.telecharger_flux("station_status")
    statuts = gbfs.lire_etats(donnees)
    date = datetime.fromtimestamp(donnees["last_updated"]).astimezone()
    statistiques = calculer_statistiques(statuts)

    lignes = [
        f"{config['network']['name']} - données du {date.astimezone():%d/%m/%Y à %H:%M}",
        f"Stations   en service {statistiques.en_service} / {statistiques.total}   hors service {statistiques.hors_service}",
        f"           vides {statistiques.vides}   pleines {statistiques.pleines}",
        f"Vélos      disponibles {statistiques.velos}   places libres {statistiques.places_libres}",
        f"           taux de remplissage {statistiques.taux_remplissage} %",
    ]
    logger.info("%s", "\n".join(lignes))


