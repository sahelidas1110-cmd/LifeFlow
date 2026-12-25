"""Frontend configuration for LifeFlow."""

import os

API_BASE_URL = os.getenv(
    "LIFEFLOW_API_BASE_URL",
    "http://127.0.0.1:8000/api/v1",
)

APP_TITLE = "LifeFlow"
APP_ICON = "🌿"
