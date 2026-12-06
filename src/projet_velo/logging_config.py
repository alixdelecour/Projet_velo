"""Configuration de la journalisation de l'application."""

import logging
import sys
from pathlib import Path

from projet_velo.config import CONFIG_PATH, DEFAULTS, load_config
from projet_velo.errors import ConfigError

LOG_PATH = Path(__file__).resolve().parents[2] / "velo.log"
NIVEAUX = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def configurer_journalisation() -> logging.Logger:
    """Configure les journaux du projet vers la console et le fichier."""
    logger = logging.getLogger("projet_velo")

    for gestionnaire in list(logger.handlers):
        if getattr(gestionnaire, "_projet_velo", False):
            logger.removeHandler(gestionnaire)
            gestionnaire.close()

    logger.setLevel(logging.INFO)
    logger.propagate = False

    gestionnaire_console = logging.StreamHandler(sys.stderr)
    gestionnaire_console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    setattr(gestionnaire_console, "_projet_velo", True)
    logger.addHandler(gestionnaire_console)

    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        gestionnaire_fichier = logging.FileHandler(LOG_PATH, encoding="utf-8")
    except OSError as erreur:
        raise ConfigError(f"Impossible d'ouvrir le fichier de journalisation : {LOG_PATH}") from erreur
    gestionnaire_fichier.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s : %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    setattr(gestionnaire_fichier, "_projet_velo", True)
    logger.addHandler(gestionnaire_fichier)

    configuration = load_config() if CONFIG_PATH.exists() else DEFAULTS
    nom_niveau = configuration["logging"]["level"]
    if not isinstance(nom_niveau, str) or nom_niveau.upper() not in NIVEAUX:
        niveaux_valides = ", ".join(NIVEAUX)
        raise ConfigError(
            f"Niveau de journalisation invalide : {nom_niveau!r}. "
            f"Valeurs possibles : {niveaux_valides}."
        )
    logger.setLevel(NIVEAUX[nom_niveau.upper()])
    return logger
