import logging

import lifeflow
from lifeflow.backend.core.config import settings
from lifeflow.backend.core.logging import setup_logging


def test_lifeflow_package_imports():
    """Verify that the LifeFlow package can be imported."""
    assert lifeflow is not None


def test_application_settings_load():
    """Verify that application settings load correctly."""
    assert settings.app_name
    assert settings.app_env
    assert settings.log_level


def test_logging_configuration():
    """Verify that application logging can be configured."""
    setup_logging()

    logger = logging.getLogger("lifeflow")

    assert logger is not None
    assert logger.name == "lifeflow"
