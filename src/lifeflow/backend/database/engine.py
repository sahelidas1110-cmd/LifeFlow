from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine

from lifeflow.backend.core.config import settings


def get_database_url() -> URL:
    """Build the PostgreSQL connection URL."""

    return URL.create(
        drivername="postgresql+psycopg",
        username=settings.database_user,
        password=settings.database_password,
        host=settings.database_host,
        port=settings.database_port,
        database=settings.database_name,
    )


def create_database_engine() -> Engine:
    """Create the SQLAlchemy database engine."""

    return create_engine(
        get_database_url(),
        pool_pre_ping=True,
    )


engine = create_database_engine()
