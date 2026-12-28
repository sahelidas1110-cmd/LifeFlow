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


def get_database_identity() -> dict:
    """Return the database identity used by this engine."""

    with engine.connect() as connection:
        
        result = connection.exec_driver_sql(
            """
            SELECT
                current_database(),
                session_user,
                current_user,
                current_setting('role'),
                inet_server_addr()::text,
                inet_server_port()
            """
        )

        database, session_user, user, active_role, host, port = result.one()


    return {
        "database": database,
        "session_user": session_user,
        "user": user,
        "active_role": active_role,
        "configured_user": settings.database_user,
        "engine_user": engine.url.username,
        "host": host,
        "port": port,
    }
