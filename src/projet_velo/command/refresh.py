import logging
from datetime import datetime, timezone

from projet_velo import gbfs, storage
from projet_velo.command import contexte

logger = logging.getLogger(__name__)


def run() -> None:
    """Rafraîchit les flux GBFS qui changent rarement et les enregistre."""
    _, net_dir = contexte()
    feeds = {
        nom_flux: gbfs.telecharger_flux(nom_flux)
        for nom_flux in storage.RARE_FEEDS
    }
    storage.save_rare_feeds(net_dir, feeds)
    logger.info("Données GBFS actualisées dans %s.", net_dir)


def read_last_updated(data: dict) -> datetime:
    """Extrait la date de mise à jour d'un fichier GBFS."""
    value = data["last_updated"]
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc).astimezone()
    return datetime.fromisoformat(value)
