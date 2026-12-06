import argparse
import logging
import re
import time
from datetime import datetime, timedelta
from pathlib import Path

from projet_velo import gbfs, storage
from projet_velo.command import contexte
from projet_velo.config import resolve
from projet_velo.errors import NetworkError, UsageError
from projet_velo.logging_config import configurer_journalisation
from projet_velo.models import Snapshot

logger = logging.getLogger(__name__)

INTERVALLE_MINIMUM = 60


def telecharger_releve() -> Snapshot:
    """Télécharge l'état de toutes les stations, sans l'enregistrer.

    Retourne:
        Le relevé, daté avec le last_updated de station_status.
    """
    donnees = gbfs.telecharger_flux("station_status")
    statuts = gbfs.lire_etats(donnees)
    date = datetime.fromtimestamp(donnees["last_updated"]).astimezone()
    return Snapshot(timestamp=date, statuses=statuts)


def convertir_duree(texte: str) -> int:
    """Convertit une durée comme "3h", "30m", "90s" ou "1h30m" en secondes.

    Lève UsageError si le texte n'est pas une durée valide.
    """
    resultat = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", texte.strip().lower())
    if resultat is None or not any(resultat.groups()):
        raise UsageError(f"Durée invalide : '{texte}'. Exemples : 3h, 30m, 1h30m, 90s.")
    heures, minutes, secondes = (int(valeur or 0) for valeur in resultat.groups())
    total = heures * 3600 + minutes * 60 + secondes
    if total <= 0:
        raise UsageError("La durée doit être supérieure à zéro.")
    return total


def convertir_date(texte: str) -> datetime:
    """Convertit une date "AAAA-MM-JJ HH:MM" en datetime.

    Lève UsageError si le format est invalide ou si la date est déjà passée.
    """
    try:
        date = datetime.strptime(texte, "%Y-%m-%d %H:%M")
    except ValueError:
        raise UsageError(f"Date invalide : '{texte}'. Format attendu : \"AAAA-MM-JJ HH:MM\".")
    if date <= datetime.now():
        raise UsageError(f"La date {texte} est déjà passée.")
    return date


def calculer_fin(args) -> datetime | None:
    """Calcule l'heure de fin de la collecte d'après --duration ou --until (None si aucune)."""
    if args.duration is not None:
        return datetime.now() + timedelta(seconds=convertir_duree(args.duration))
    if args.until is not None:
        return convertir_date(args.until)
    return None


def collecter(net_dir: Path, interval: int, fin: datetime | None = None, une_fois: bool = False) -> None:
    """Enregistre un relevé toutes les `interval` secondes.

    La collecte s'arrête après un relevé (une_fois), à l'heure de fin (fin), ou avec Ctrl+C.
    Un relevé identique au précédent (même last_updated) n'est pas enregistré.
    Une erreur réseau est journalisée et la collecte continue.
    À la fin, un bilan est affiché.
    """
    derniere_date = storage.last_snapshot_time(net_dir)   # pour éviter un doublon au démarrage
    nombre = 0
    debut = None
    dernier = None

    if not une_fois:
        message = f"Collecte en cours (un relevé toutes les {interval} s"
        message += f", jusqu'au {fin:%d/%m/%Y %H:%M})." if fin else "). Ctrl+C pour arrêter."
        logger.info("%s", message)

    try:
        while True:
            try:
                releve = telecharger_releve()
                if releve.timestamp == derniere_date:
                    logger.debug("Relevé identique au précédent, non enregistré.")
                else:
                    storage.append_snapshot(net_dir, releve)
                    derniere_date = releve.timestamp
                    nombre += 1
                    if debut is None:
                        debut = releve.timestamp
                    dernier = releve.timestamp
                    logger.info(
                        "Relevé %d enregistré : %s",
                        nombre,
                        releve.timestamp.strftime("%d/%m/%Y %H:%M:%S"),
                    )
            except NetworkError as erreur:
                logger.warning("Erreur réseau, nouvel essai au prochain relevé : %s", erreur)

            if une_fois:
                break
            if fin is not None:
                restant = (fin - datetime.now()).total_seconds()
                if restant <= 0:
                    break
                time.sleep(min(interval, restant))   # ne pas dormir au-delà de l'heure de fin
            else:
                time.sleep(interval)
    except KeyboardInterrupt:
        logger.info("Collecte interrompue par l'utilisateur.")

    afficher_bilan(nombre, debut, dernier)


def afficher_bilan(nombre: int, debut: datetime | None, fin: datetime | None) -> None:
    """Journalise le bilan de la collecte : nombre de relevés, début, fin."""
    logger.info("Bilan : %d relevé(s) enregistré(s)", nombre)
    if debut is not None:
        logger.info("Début : %s", debut.strftime("%d/%m/%Y %H:%M:%S"))
        logger.info("Fin   : %s", fin.strftime("%d/%m/%Y %H:%M:%S"))


def run(args) -> None:
    """velo collect : enregistre l'état du réseau selon les options données."""
    config, net_dir = contexte()

    # Priorité : option --interval > config.yaml
    interval = resolve(args.interval, config["collect"]["interval_seconds"])
    if interval < INTERVALLE_MINIMUM:
        raise UsageError(f"L'intervalle doit être d'au moins {INTERVALLE_MINIMUM} secondes.")

    fin = calculer_fin(args)
    collecter(net_dir, interval, fin=fin, une_fois=args.once)


if __name__ == "__main__":
    configurer_journalisation()
    # Test sans cli.py : simule "velo collect --once"
    run(argparse.Namespace(interval=None, duration=None, until=None, once=True))