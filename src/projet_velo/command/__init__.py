"""Une commande = un fichier avec une fonction run(args)."""

import logging
from pathlib import Path

from projet_velo import storage
from projet_velo.config import load_config

logger = logging.getLogger(__name__)


def contexte() -> tuple[dict, Path]:
    """Renvoie la configuration et le dossier du réseau (ex. <data>/vlille)."""
    config = load_config()
    return config, storage.network_dir(config["data"]["folder"])


def avertir_si_ancien(net_dir: Path, config: dict) -> None:
    """Avertit si les fichiers rares sont absents ou trop anciens."""
    age = storage.rare_feeds_age_days(net_dir)
    if age is None or age > config["refresh"]["max_age_days"]:
        logger.warning("Données de stations anciennes, lancez 'velo refresh'.")


def noms_stations(net_dir: Path) -> dict[str, str]:
    """Renvoie {station_id: nom} d'après station_information.json."""
    from projet_velo.gbfs import lire_stations

    stations = lire_stations(storage.read_feed(net_dir, "station_information"))
    return {s.station_id: s.name for s in stations}