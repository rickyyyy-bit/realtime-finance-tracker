"""The database engine and the base every model inherits from.

The key thing here is that nothing connects until you actually ask it to. Importing
a model doesn't open a connection or even need a Postgres driver installed — the
engine is built the first time something really needs it. That's what lets the unit
tests run on a bare machine, and it's a habit I picked up after one too many test
suites that wouldn't start without a live database.
"""
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

_engine: Engine | None = None
_SessionFactory: sessionmaker[Session] | None = None


class Base(DeclarativeBase):
    """Every ORM model inherits from this."""
    pass


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
    return _engine


def get_sessionmaker() -> sessionmaker[Session]:
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(
            bind=get_engine(), autoflush=False, autocommit=False, future=True
        )
    return _SessionFactory


def SessionLocal() -> Session:
    """Hand back a fresh session (engine gets wired up on the first call)."""
    return get_sessionmaker()()


def create_all() -> None:
    """Create the tables. Handy for local runs and tests — production uses Alembic."""
    import app.models  # noqa: F401  -- importing registers every model on Base

    Base.metadata.create_all(bind=get_engine())
