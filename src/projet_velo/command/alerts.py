import logging
from dataclasses import dataclass, field
from datetime import datetime

from projet_velo import gbfs
from projet_velo.command import avertir_si_ancien, contexte, noms_stations
from projet_velo.config import resolve
from projet_velo.models import StationStatus

logger = logging.getLogger(__name__)


@dataclass
class Alerts:
    """Stations en alerte, classées par type."""

    out_of_service: list[StationStatus] = field(default_factory=list)
    empty: list[StationStatus] = field(default_factory=list)
    full: list[StationStatus] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.out_of_service or self.empty or self.full)


def is_out_of_service(status: StationStatus) -> bool:
    """Hors service : non installée, ou location/retour impossible."""
    return not (
        status.is_installed and status.is_renting and status.is_returning
    )


def _station_id_sort_key(status: StationStatus) -> tuple[int, int | str]:
    station_id = status.station_id
    if station_id.isdigit():
        return (0, int(station_id))
    return (1, station_id)



def compute_alerts(
    statuses: list[StationStatus],
    low_bikes: int,
    low_docks: int,
) -> Alerts:
    """Classe les statuts, sans signaler deux fois une station hors service."""
    alerts = Alerts()
    for status in statuses:
        if is_out_of_service(status):
            alerts.out_of_service.append(status)
        elif status.bikes_available <= low_bikes:
            alerts.empty.append(status)
        elif status.docks_available <= low_docks:
            alerts.full.append(status)

    for group in (alerts.out_of_service, alerts.empty, alerts.full):
        group.sort(key=_station_id_sort_key)
    return alerts


def _formater_section(
    titre: str,
    intitule_valeur: str,
    lignes: list[tuple[str, str, str]],
) -> list[str]:
    largeur_id = max(len("ID"), *(len(ligne[0]) for ligne in lignes))
    largeur_nom = max(len("STATION"), *(len(ligne[1]) for ligne in lignes))
    largeur_valeur = max(len(intitule_valeur), *(len(ligne[2]) for ligne in lignes))

    lignes_affichees = [
        f"  {titre} · {len(lignes)}",
        f"  {'ID':>{largeur_id}}  {'STATION':<{largeur_nom}}  {intitule_valeur:>{largeur_valeur}}",
        f"  {'-' * largeur_id}  {'-' * largeur_nom}  {'-' * largeur_valeur}",
    ]
    lignes_affichees.extend(
        f"  {id_station:>{largeur_id}}  {nom_station:<{largeur_nom}}  {valeur:>{largeur_valeur}}"
        for id_station, nom_station, valeur in lignes
    )
    return lignes_affichees


def motif_hors_service(statut: StationStatus) -> str:
    motifs = []
    if not statut.is_installed:
        motifs.append("non installée")
    if not statut.is_renting:
        motifs.append("location arrêtée")
    if not statut.is_returning:
        motifs.append("retour arrêté")
    return ", ".join(motifs)


def _afficher_panneau(reseau: str, date_donnees: datetime, sections: list[list[str]]) -> None:
    lignes = [
        f"  {reseau.upper()}  /  ALERTES",
        f"  Données du {date_donnees:%d/%m/%Y à %H:%M}",
    ]
    if sections:
        for section in sections:
            lignes.append("")
            lignes.extend(section)
    else:
        lignes.extend(["", "  * Aucune alerte actuellement."])

    largeur = max(len(ligne) for ligne in lignes)
    bordure = f"+{'-' * (largeur + 2)}+"
    panneau = [bordure]
    panneau.extend(f"| {ligne:<{largeur}} |" for ligne in lignes)
    panneau.append(bordure)
    logger.info("%s", "\n".join(panneau))


def run(args) -> None:
    """Affiche les alertes des stations du réseau."""
    config, net_dir = contexte()
    avertir_si_ancien(net_dir, config)
    noms = noms_stations(net_dir)

    seuil_velos = resolve(args.low_bikes, config["alerts"]["low_bikes"])
    seuil_places = resolve(args.low_docks, config["alerts"]["low_docks"])

    donnees = gbfs.telecharger_flux("station_status")
    statuts = gbfs.lire_etats(donnees)
    alertes = compute_alerts(statuts, seuil_velos, seuil_places)
    date = datetime.fromtimestamp(donnees["last_updated"]).astimezone()
    sections = []
    if alertes.out_of_service:
        lignes = [
            (
                statut.station_id,
                noms.get(statut.station_id, "?"),
                motif_hors_service(statut),
            )
            for statut in alertes.out_of_service
        ]
        sections.append(_formater_section("HORS SERVICE", "MOTIF", lignes))
    if alertes.empty:
        lignes = [
            (
                statut.station_id,
                noms.get(statut.station_id, "?"),
                str(statut.bikes_available),
            )
            for statut in alertes.empty
        ]
        sections.append(_formater_section("PEU DE VÉLOS", "VÉLOS", lignes))
    if alertes.full:
        lignes = [
            (
                statut.station_id,
                noms.get(statut.station_id, "?"),
                str(statut.docks_available),
            )
            for statut in alertes.full
        ]
        sections.append(_formater_section("PEU DE PLACES LIBRES", "PLACES", lignes))

    _afficher_panneau(config["network"]["name"], date, sections)
