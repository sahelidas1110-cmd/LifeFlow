from sqlalchemy.orm import Session, sessionmaker

from lifeflow.backend.database.engine import engine

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
)
