"""Commande velo history : afficher les périodes et relevés enregistrés."""

import logging
from datetime import date, timedelta

from projet_velo import storage
from projet_velo.command import contexte
from projet_velo.errors import UsageError
from projet_velo.models import Period, Snapshot

# Deux relevés consécutifs appartiennent à la même période si leur écart
# reste inférieur ou égal à 3 fois l'intervalle de collecte.
MULTIPLICATEUR_SEUIL = 3
logger = logging.getLogger(__name__)


def decouper_periodes(releves: list[Snapshot], seuil_secondes: float) -> list[Period]:
    """Découpe une liste de relevés (triés par date) en périodes sans interruption.

    Paramètres:
        releves: relevés triés du plus ancien au plus récent.
        seuil_secondes: écart maximal entre deux relevés d'une même période.

    Retourne:
        La liste des périodes, numérotées à partir de 1.
    """
    periodes: list[Period] = []
    for releve in releves:
        if periodes and (releve.timestamp - periodes[-1].end).total_seconds() <= seuil_secondes:
            periodes[-1].end = releve.timestamp
            periodes[-1].n_snapshots += 1
        else:
            periodes.append(
                Period(
                    number=len(periodes) + 1,
                    start=releve.timestamp,
                    end=releve.timestamp,
                    n_snapshots=1,
                )
            )
    return periodes


def filtrer_periodes(periodes: list[Period], debut: date | None, fin: date | None) -> list[Period]:
    """Garde les périodes qui ont au moins un jour en commun avec l'intervalle [debut, fin]."""
    resultat = []
    for periode in periodes:
        if debut is not None and periode.end.date() < debut:
            continue
        if fin is not None and periode.start.date() > fin:
            continue
        resultat.append(periode)
    return resultat


def formater_duree(duree: timedelta) -> str:
    """Formate une durée en heures et minutes, par exemple « 3 h 00 »."""
    minutes = int(duree.total_seconds() // 60)
    return f"{minutes // 60} h {minutes % 60:02d}"


def convertir_jour(texte: str | None) -> date | None:
    """Convertit une date « AAAA-MM-JJ » (ou None). Lève UsageError si le format est invalide."""
    if texte is None:
        return None
    try:
        return date.fromisoformat(texte)
    except ValueError:
        raise UsageError(f"Date invalide : '{texte}'. Format attendu : AAAA-MM-JJ.")


def afficher_historique(nom_reseau: str, periodes: list[Period]) -> None:
    """Journalise le tableau des périodes : numéro, début, fin, durée, nombre de relevés."""
    total = sum(p.n_snapshots for p in periodes)
    lignes = [
        f"Historique {nom_reseau} : {len(periodes)} période(s), {total} relevé(s)",
        "",
        f"{'#':<4}{'Début':<20}{'Fin':<20}{'Durée':>8}{'Relevés':>10}",
    ]
    for p in periodes:
        lignes.append(
            f"{p.number:<4}"
            f"{p.start:%d/%m/%Y %H:%M}    "
            f"{p.end:%d/%m/%Y %H:%M}    "
            f"{formater_duree(p.end - p.start):>8}"
            f"{p.n_snapshots:>10}"
        )
    logger.info("%s", "\n".join(lignes))


def run(args) -> None:
    """velo history : affiche les périodes de collecte, éventuellement filtrées par dates."""
    config, net_dir = contexte()
    debut = convertir_jour(args.date_from)
    fin = convertir_jour(args.date_to)
    if debut and fin and debut > fin:
        raise UsageError("La date de début (--from) est après la date de fin (--to).")

    # Les périodes sont calculées sur TOUT l'historique, pour que leurs numéros
    # restent les mêmes quelle que soit la sélection (velo query --period les utilise).
    releves = storage.read_history(net_dir)
    if not releves:
        logger.info("Aucun historique enregistré. Lancez 'velo collect' pour commencer une collecte.")
        return

    seuil = MULTIPLICATEUR_SEUIL * config["collect"]["interval_seconds"]
    periodes = filtrer_periodes(decouper_periodes(releves, seuil), debut, fin)
    if not periodes:
        logger.info("Aucune période enregistrée sur ces dates.")
        return

    afficher_historique(config["network"]["name"], periodes)