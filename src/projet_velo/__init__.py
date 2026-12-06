import logging

logger = logging.getLogger(__name__)


def main() -> None:
    from projet_velo.logging_config import configurer_journalisation

    configurer_journalisation()
    logger.info("Hello from projet-velo!")
