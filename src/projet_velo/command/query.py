import logging
from collections import defaultdict
from datetime import datetime, time

from projet_velo import storage
from projet_velo.command import contexte, noms_stations
from projet_velo.command.alerts import is_out_of_service
from projet_velo.command.history import (
    MULTIPLICATEUR_SEUIL,
    decouper_periodes,
    formater_duree,
)
from projet_velo.errors import DataError, UsageError
from projet_velo.models import Period, Snapshot

logger = logging.getLogger(__name__)

METRIQUES = ("avg_bikes", "avg_docks", "empty_rate", "full_rate")
REGROUPEMENTS = ("station", "hour", "weekday", "day")

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
JOURS_ANGLAIS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def convertir_date_heure(texte: str, fin_de_journee: bool = False) -> datetime:
    """Convertit « AAAA-MM-JJ » ou « AAAA-MM-JJ HH:MM » en datetime.

    Sans heure, on prend le début de la journée (ou la fin si fin_de_journee=True).
    """
    for format_date in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            resultat = datetime.strptime(texte, format_date)
        except ValueError:
            continue
        if format_date == "%Y-%m-%d" and fin_de_journee:
            resultat = datetime.combine(resultat.date(), time(23, 59, 59))
        return resultat
    raise UsageError(f"Date invalide : '{texte}'. Formats acceptés : AAAA-MM-JJ ou \"AAAA-MM-JJ HH:MM\".")


def convertir_jours(textes: list[str]) -> set[int]:
    """Convertit --days en numéros de jours (0 = lundi … 6 = dimanche).

    Accepte « weekdays », « weekend », ou une liste de jours (lundi, mardi… ou mon, tue…).
    """
    jours: set[int] = set()
    for texte in textes:
        for morceau in texte.lower().split(","):
            morceau = morceau.strip()
            if not morceau:
                continue
            if morceau == "weekdays":
                jours.update(range(5))
            elif morceau == "weekend":
                jours.update((5, 6))
            elif morceau in JOURS:
                jours.add(JOURS.index(morceau))
            elif morceau in JOURS_ANGLAIS:
                jours.add(JOURS_ANGLAIS.index(morceau))
            else:
                raise UsageError(
                    f"Jour invalide : '{morceau}'. Utilisez weekdays, weekend, ou des jours (lundi, mardi…)."
                )
    return jours


def convertir_heures(texte: str) -> tuple[int, int]:
    """Convertit une plage « 7-9 » en (7, 9) : de 7 h 00 inclus à 9 h 00 exclu."""
    try:
        debut, fin = (int(valeur) for valeur in texte.split("-"))
    except ValueError:
        raise UsageError(f"Plage horaire invalide : '{texte}'. Exemple : 7-9.")
    if not (0 <= debut < fin <= 24):
        raise UsageError(f"Plage horaire invalide : '{texte}'. Il faut 0 <= début < fin <= 24.")
    return debut, fin


def selectionner(releves: list[Snapshot], periodes: list[Period], args) -> list[Snapshot]:
    """Garde les relevés qui correspondent aux options de sélection (date, période, jours, heures)."""
    debut = fin = None
    if args.date:
        debut = convertir_date_heure(args.date)
        fin = convertir_date_heure(args.date, fin_de_journee=True)
    if args.date_from:
        debut = convertir_date_heure(args.date_from)
    if args.date_to:
        fin = convertir_date_heure(args.date_to, fin_de_journee=True)

    periodes_choisies = None
    if args.period:
        numeros_existants = {p.number for p in periodes}
        inconnues = [n for n in args.period if n not in numeros_existants]
        if inconnues:
            raise UsageError(f"Période(s) inconnue(s) : {', '.join(map(str, inconnues))}. Voir 'velo history'.")
        periodes_choisies = [p for p in periodes if p.number in args.period]

    jours = convertir_jours(args.days) if args.days else None
    heures = convertir_heures(args.hours) if args.hours else None

    resultat = []
    for releve in releves:
        moment = releve.timestamp.replace(tzinfo=None)    # heure locale, pour comparer aux options
        if debut and moment < debut:
            continue
        if fin and moment > fin:
            continue
        if periodes_choisies is not None and not any(
            p.start <= releve.timestamp <= p.end for p in periodes_choisies
        ):
            continue
        if jours is not None and moment.weekday() not in jours:
            continue
        if heures is not None and not (heures[0] <= moment.hour < heures[1]):
            continue
        resultat.append(releve)
    return resultat


def periodes_concernees(releves: list[Snapshot], periodes: list[Period]) -> list[Period]:
    """Renvoie les périodes qui contiennent au moins un des relevés donnés."""
    return [p for p in periodes if any(p.start <= r.timestamp <= p.end for r in releves)]


def comporte_interruptions(releves: list[Snapshot], periodes: list[Period], args) -> bool:
    """Vrai si la sélection n'est pas couverte par une seule période sans interruption.

    C'est le cas si les relevés viennent de plusieurs périodes, ou si une plage
    horaire / un filtre de jours découpe la période en plusieurs morceaux.
    """
    if len(periodes_concernees(releves, periodes)) > 1:
        return True
    return bool(args.hours or args.days) and len({r.timestamp.date() for r in releves}) > 1



def cle_de_groupe(regroupement: str | None, releve: Snapshot, station_id: str):
    """Renvoie la clé de regroupement d'une ligne (une station dans un relevé)."""
    moment = releve.timestamp
    if regroupement == "station":
        return station_id
    if regroupement == "hour":
        return moment.hour
    if regroupement == "weekday":
        return moment.weekday()
    if regroupement == "day":
        return moment.date()
    return "réseau"


def calculer(releves: list[Snapshot], metriques: list[str], regroupement: str | None,
             station: str | None) -> dict:
    """Calcule les métriques demandées pour chaque groupe.

    Les moyennes portent sur toutes les lignes. Les taux (empty_rate, full_rate)
    ne portent que sur les stations en service, comme velo alerts : une station
    hors service n'est jamais comptée comme vide ou pleine.

    Retourne:
        {clé du groupe: {"avg_bikes": …, …, "releves": nombre de relevés}}
    """
    sommes = defaultdict(
        lambda: {"bikes": 0, "docks": 0, "vides": 0, "pleines": 0, "lignes": 0, "en_service": 0}
    )
    instants = defaultdict(set)

    for releve in releves:
        for statut in releve.statuses:
            if station is not None and statut.station_id != station:
                continue
            cle = cle_de_groupe(regroupement, releve, statut.station_id)
            s = sommes[cle]
            s["bikes"] += statut.bikes_available
            s["docks"] += statut.docks_available
            s["lignes"] += 1
            if not is_out_of_service(statut):
                s["en_service"] += 1
                s["vides"] += statut.bikes_available == 0
                s["pleines"] += statut.docks_available == 0
            instants[cle].add(releve.timestamp)

    resultats = {}
    for cle, s in sommes.items():
        n = s["lignes"]
        en_service = s["en_service"]
        valeurs = {
            "avg_bikes": s["bikes"] / n,
            "avg_docks": s["docks"] / n,
            "empty_rate": s["vides"] / en_service if en_service else None,
            "full_rate": s["pleines"] / en_service if en_service else None,
        }
        resultats[cle] = {m: valeurs[m] for m in metriques}
        resultats[cle]["releves"] = len(instants[cle])
    return resultats


def trier(resultats: dict, metriques: list[str], regroupement: str | None, top: int | None) -> list:
    """Trie les groupes et garde les N premiers.

    Par station : du plus grand au plus petit sur la première métrique (c'est un classement).
    Par heure, jour de semaine ou jour : dans l'ordre chronologique.
    """
    lignes = list(resultats.items())
    if regroupement == "station":
        lignes.sort(key=lambda item: item[1][metriques[0]] or 0, reverse=True)
    else:
        lignes.sort(key=lambda item: item[0] if item[0] != "réseau" else 0)
    return lignes[:top] if top else lignes


def formater_valeur(metrique: str, valeur: float | None) -> str:
    """Formate une valeur : pourcentage pour les taux, une décimale pour les moyennes."""
    if valeur is None:
        return "—"
    if metrique.endswith("_rate"):
        return f"{round(valeur * 100)} %"
    return f"{valeur:.1f}"


def formater_cle(regroupement: str | None, cle, noms: dict[str, str]) -> str:
    """Formate la clé d'un groupe pour l'affichage."""
    if regroupement == "station":
        return f"{cle} {noms.get(cle, '?')}"
    if regroupement == "hour":
        return f"{cle:02d} h"
    if regroupement == "weekday":
        return JOURS[cle]
    if regroupement == "day":
        return cle.strftime("%d/%m/%Y")
    return str(cle)


def afficher_resultats(lignes: list, metriques: list[str], regroupement: str | None,
                       noms: dict[str, str]) -> None:
    """Journalise le tableau des résultats."""
    titre = {"station": "Station", "hour": "Heure", "weekday": "Jour", "day": "Date"}.get(regroupement, "")
    largeur = max([len(titre)] + [len(formater_cle(regroupement, c, noms)) for c, _ in lignes]) + 2
    entete = f"{titre:<{largeur}}" + "".join(f"{m:>14}" for m in metriques) + f"{'Relevés':>10}"
    lignes_affichees = [entete]
    for cle, valeurs in lignes:
        ligne = f"{formater_cle(regroupement, cle, noms):<{largeur}}"
        ligne += "".join(f"{formater_valeur(m, valeurs[m]):>14}" for m in metriques)
        ligne += f"{valeurs['releves']:>10}"
        lignes_affichees.append(ligne)
    logger.info("%s", "\n".join(lignes_affichees))


def afficher_periodes_disponibles(periodes: list[Period]) -> None:
    """Journalise les périodes disponibles (quand la sélection est vide)."""
    if not periodes:
        logger.warning("Aucun historique enregistré. Lancez 'velo collect'.")
        return
    lignes = ["Périodes disponibles :"]
    lignes.extend(
        f"  {p.number}  {p.start:%d/%m/%Y %H:%M} -> {p.end:%d/%m/%Y %H:%M}"
        f"  ({formater_duree(p.end - p.start)}, {p.n_snapshots} relevés)"
        for p in periodes
    )
    logger.warning("%s", "\n".join(lignes))


def run(args) -> None:
    """velo query : calcule des métriques sur une sélection de l'historique."""
    config, net_dir = contexte()
    if args.top is not None and args.top <= 0:
        raise UsageError("--top doit être un entier positif.")

    releves = storage.read_history(net_dir)
    seuil = MULTIPLICATEUR_SEUIL * config["collect"]["interval_seconds"]
    periodes = decouper_periodes(releves, seuil)

    selection = selectionner(releves, periodes, args)
    if args.station is not None:
        selection = [r for r in selection if any(s.station_id == args.station for s in r.statuses)]

    if not selection:
        afficher_periodes_disponibles(periodes)
        raise DataError("Aucune donnée sur la sélection demandée.")

    numeros = [str(p.number) for p in periodes_concernees(selection, periodes)]
    logger.info(
        "Données : période%s %s - %d relevés",
        "s" if len(numeros) > 1 else "",
        ", ".join(numeros),
        len(selection),
    )
    if comporte_interruptions(selection, periodes, args):
        logger.warning("La sélection comporte des interruptions.")

    resultats = calculer(selection, args.metric, args.by, args.station)
    lignes = trier(resultats, args.metric, args.by, args.top)
    noms = noms_stations(net_dir) if args.by == "station" else {}
    afficher_resultats(lignes, args.metric, args.by, noms)