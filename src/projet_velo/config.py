"""Lecture et création de config.yaml."""

from pathlib import Path

import yaml

from projet_velo.errors import ConfigError

# Où est rangé le fichier (pathlib marche sous Windows et Linux).
CONFIG_PATH = Path.home() / ".config" / "velo" / "config.yaml"

# Valeurs par défaut du code (la seule URL du projet est celle de gbfs.json).
DEFAULTS = {
    "network": {
        "name": "V'Lille",
        "gbfs_url": "https://media.ilevia.fr/opendata/gbfs.json",
    },
    "data": {"folder": str(Path.home() / ".local" / "share" / "velo")},
    "refresh": {"max_age_days": 7},
    "collect": {"interval_seconds": 120},
    "alerts": {"low_bikes": 2, "low_docks": 2},
    "dashboard": {"refresh_seconds": 60},
    "logging": {"level": "INFO"},
}

# Réglages numériques à vérifier : (section, clé, minimum autorisé)
MINIMUMS = [
    ("refresh", "max_age_days", 1),
    ("collect", "interval_seconds", 60),
    ("alerts", "low_bikes", 0),
    ("alerts", "low_docks", 0),
    ("dashboard", "refresh_seconds", 60),
]


def write_default_config(force: bool = False) -> bool:
    """Crée config.yaml. Renvoie False s'il existe déjà (sauf si force=True)."""
    if CONFIG_PATH.exists() and not force:
        return False
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(DEFAULTS, f, allow_unicode=True, sort_keys=False)
    return True


def load_config() -> dict:
    """Lit config.yaml, complète avec les valeurs par défaut, et vérifie les réglages."""
    if not CONFIG_PATH.exists():
        raise ConfigError("Configuration introuvable. Lancez 'velo init'.")

    # 1. Lire le fichier.
    with open(CONFIG_PATH, encoding="utf-8") as f:
        fichier = yaml.safe_load(f) or {}

    # 2. Pour chaque section : valeurs par défaut, remplacées par celles du fichier.
    config = {}
    for section, defauts in DEFAULTS.items():
        config[section] = {**defauts, **fichier.get(section, {})}

    # 3. Vérifier les réglages numériques.
    for section, cle, minimum in MINIMUMS:
        valeur = config[section][cle]
        if not isinstance(valeur, int) or valeur < minimum:
            raise ConfigError(f"Réglage '{section}.{cle}' invalide : entier >= {minimum} attendu.")

    return config


def resolve(option_cli, valeur_config):
    """Priorité : option de la commande, sinon valeur de config.yaml."""
    return option_cli if option_cli is not None else valeur_config