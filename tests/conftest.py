import pytest
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

import lifeflow.backend.models  # noqa: F401
from lifeflow.backend.core.config import settings
from lifeflow.backend.database.base import Base
from lifeflow.backend.database.dependencies import get_db
from lifeflow.backend.main import app


@pytest.fixture(scope="session")
def test_engine():
    """Create an engine connected to the dedicated test database."""

    test_database_url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.database_user,
        password=settings.database_password,
        host=settings.database_host,
        port=settings.database_port,
        database="lifeflow_test_db",
    )

    engine = create_engine(test_database_url, pool_pre_ping=True)

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    """Provide an isolated database transaction for each test."""

    connection = test_engine.connect()
    transaction = connection.begin()

    session = Session(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    """Provide a FastAPI client using the test database."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client

    app.dependency_overrides.clear()
