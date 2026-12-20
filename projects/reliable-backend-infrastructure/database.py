import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# PostgreSQL is the target database. SQLite is the local fallback so the
# application and tests can run before PostgreSQL is installed.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tasks.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    """Base class for SQLAlchemy database models."""


def get_db() -> Generator[Session, None, None]:
    """Provide one database session per API request and always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
