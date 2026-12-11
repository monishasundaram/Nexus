import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.database import Base, get_db
from app.main import app


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "")  # e.g. postgresql+psycopg2://user:pw@host/db ; empty = in-memory SQLite


def _make_engine():
    """In-memory SQLite by default; a real database when TEST_DATABASE_URL points at one (used by the PostgreSQL CI job)."""
    if TEST_DATABASE_URL and not TEST_DATABASE_URL.startswith("sqlite"):
        eng = create_engine(TEST_DATABASE_URL)
        Base.metadata.drop_all(eng)  # every test starts from an empty schema
        Base.metadata.create_all(eng)
        return eng
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(eng, "connect")
    def _fk(conn, _):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(eng)
    return eng


@pytest.fixture()
def client():
    engine = _make_engine()
    Session = sessionmaker(bind=engine, autoflush=False)
    opened = []  # some tests pull a session straight from the override and never close it; PostgreSQL then blocks DROP TABLE

    def override():
        db = Session()
        opened.append(db)
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    with TestClient(app, base_url="http://localhost") as c:
        yield c
    app.dependency_overrides.clear()
    for db in opened:
        db.close()
    engine.dispose()


@pytest.fixture(autouse=True)
def _relaxed_rate_limit(monkeypatch):
    """The suite makes many heavy calls in a few seconds; the rate limiter has its own tests."""
    from app import config, security
    monkeypatch.setattr(config, "HEAVY_LIMIT_PER_MINUTE", 100_000)
    security.limiter.reset()
