import logging

from lifeflow.backend.core.config import settings
from lifeflow.backend.core.logging import setup_logging


def initialize_application() -> None:
    """Initialize application-wide configuration and logging."""

    setup_logging()

    logger = logging.getLogger("lifeflow")

    logger.info(
        "%s application initialized in %s environment.",
        settings.app_name,
        settings.app_env,
    )
