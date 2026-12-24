"""Fixtures communes aux tests.

Base de test : TEST_DATABASE_URL si elle est définie (une base PostgreSQL distincte, jamais
celle de démonstration), sinon SQLite en mémoire. La contrainte anti-chevauchement (SCRUM-34)
n'existe que sur PostgreSQL : son test est ignoré sur SQLite.
"""
import os
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import rules
from app.config import TIMEZONE
from app.database import Base, get_db
from app.main import app
from app.models import Room

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite://")
IS_SQLITE = TEST_DATABASE_URL.startswith("sqlite")

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
    poolclass=StaticPool if IS_SQLITE else None,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture()
def db_engine():
    if not IS_SQLITE:
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        db.add_all([
            Room(name="Salle test A", capacity=20, location="Bâtiment A", equipment="Tableau"),
            Room(name="Salle test B", capacity=10, location="Bâtiment B", equipment="Écran"),
        ])
        db.commit()
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_engine):
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    # Sans `with` : on ne déclenche pas le démarrage de l'API, qui viserait la vraie base.
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def freeze_now(monkeypatch):
    """Fixe « maintenant » (heure locale de l'école) pour tester les créneaux déjà passés."""
    def _freeze(year, month, day, hour=0, minute=0):
        frozen = datetime(year, month, day, hour, minute, tzinfo=TIMEZONE)
        monkeypatch.setattr(rules, "now_local", lambda: frozen)
    return _freeze
