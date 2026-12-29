import os
from datetime import datetime

os.environ.setdefault("PASSWORD_ITERATIONS", "1000")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import rules
from app.config import TIMEZONE
from app.database import Base, get_db
from app.main import app
from app.models import Room, User
from app.security import create_access_token, hash_password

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


def add_user(email, full_name, role="user", password="motdepasse1"):
    """Crée un compte directement en base et renvoie (id, en-têtes d'authentification)."""
    with TestingSessionLocal() as db:
        user = User(email=email, full_name=full_name, password_hash=hash_password(password), role=role)
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token(user.id, user.role)
        return user.id, {"Authorization": f"Bearer {token}"}


def _override_db():
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()
    app.dependency_overrides[get_db] = override_get_db


@pytest.fixture()
def anonymous_client(db_engine):
    """Visiteur non connecté."""
    _override_db()
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def client(db_engine):
    """Utilisateur connecté (rôle « user »)."""
    _override_db()
    _, headers = add_user("etudiant@test.ma", "Étudiant Test")
    test_client = TestClient(app)
    test_client.headers.update(headers)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_client(db_engine):
    """Administrateur connecté."""
    _override_db()
    _, headers = add_user("admin@test.ma", "Admin Test", role="admin")
    test_client = TestClient(app)
    test_client.headers.update(headers)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def other_user_headers(db_engine):
    """En-têtes d'un second utilisateur, pour tester « seul l'auteur peut annuler »."""
    _, headers = add_user("autre@test.ma", "Autre Étudiant")
    return headers


@pytest.fixture()
def freeze_now(monkeypatch):
    def _freeze(year, month, day, hour=0, minute=0):
        frozen = datetime(year, month, day, hour, minute, tzinfo=TIMEZONE)
        monkeypatch.setattr(rules, "now_local", lambda: frozen)
    return _freeze