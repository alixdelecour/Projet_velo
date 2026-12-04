"""Exceptions de l'outil."""


class VeloError(Exception):
    """Erreur de base : affichée proprement, sans trace."""


class ConfigError(VeloError):
    """Configuration invalide."""


class NetworkError(VeloError):
    """Réseau indisponible ou réponse invalide."""

class DataError(VeloError):
    """Données absentes ou invalides."""


class UsageError(VeloError):
    """Utilisation invalide d'une commande."""