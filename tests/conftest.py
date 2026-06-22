"""Test fakes. The whole point of these is that I can test the interesting logic
without standing up Postgres or Kafka first — a fake producer that just remembers
what it was handed, a fake analytics sink that does the same, and a barebones
session for the create paths."""
import pytest


class FakeProducer:
    """Records published events instead of hitting a broker."""

    def __init__(self):
        self.events = []

    def publish(self, topic, event):
        self.events.append((topic, event))


class FakeAnalyticsSink:
    """Records rows instead of streaming them to BigQuery."""

    def __init__(self):
        self.rows = []

    def record_transaction(self, event):
        self.rows.append(event)


class FakeSession:
    """Minimal stand-in for a SQLAlchemy Session for create_* paths."""

    def __init__(self):
        self.added = []
        self._next_id = 1

    def add(self, obj):
        self.added.append(obj)

    def commit(self):
        pass

    def refresh(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = self._next_id
            self._next_id += 1


@pytest.fixture
def fake_producer():
    return FakeProducer()


@pytest.fixture
def fake_analytics():
    return FakeAnalyticsSink()


@pytest.fixture
def db_session():
    """A real SQLAlchemy session bound to a fresh in-memory SQLite database.

    Lets us exercise DB-backed paths (e.g. the Kafka consumer's ``handle_event``)
    without Postgres. The lazy engine in ``app.db.database`` is pointed at SQLite
    and reset afterwards so tests stay isolated.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool

    import app.db.database as dbmod

    dbmod._engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    dbmod._SessionFactory = None  # force rebind to the test engine
    dbmod.create_all()

    session = dbmod.SessionLocal()
    try:
        yield session
    finally:
        session.close()
        dbmod._engine = None
        dbmod._SessionFactory = None


@pytest.fixture
def fake_session():
    return FakeSession()
