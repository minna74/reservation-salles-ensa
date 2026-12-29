"""SCRUM-11 : créer un compte, se connecter, et refuser les visiteurs non connectés."""
from datetime import date, timedelta

from app.models import User
from tests.conftest import TestingSessionLocal

NEW = {"full_name": "Fatima Joubir", "email": "fatima@test.ma", "password": "motdepasse1"}


def tomorrow():
    return (date.today() + timedelta(days=1)).isoformat()


def test_register_then_login(anonymous_client):
    created = anonymous_client.post("/auth/register", json=NEW)
    assert created.status_code == 201
    assert created.json()["user"]["role"] == "user"
    logged = anonymous_client.post("/auth/login", json={"email": NEW["email"], "password": NEW["password"]})
    assert logged.status_code == 200
    token = logged.json()["access_token"]
    me = anonymous_client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["email"] == NEW["email"]


def test_password_is_never_stored_in_clear(anonymous_client):
    anonymous_client.post("/auth/register", json=NEW)
    with TestingSessionLocal() as db:
        stored = db.query(User).filter(User.email == NEW["email"]).one().password_hash
    assert NEW["password"] not in stored
    assert stored.startswith("pbkdf2_sha256$")


def test_wrong_credentials_give_a_clear_error(anonymous_client):
    anonymous_client.post("/auth/register", json=NEW)
    wrong_password = anonymous_client.post("/auth/login", json={"email": NEW["email"], "password": "faux-mot-de-passe"})
    unknown_email = anonymous_client.post("/auth/login", json={"email": "inconnu@test.ma", "password": "motdepasse1"})
    assert wrong_password.status_code == 401 and unknown_email.status_code == 401
    assert wrong_password.json()["detail"] == "E-mail ou mot de passe incorrect."


def test_duplicate_email_is_refused(anonymous_client):
    anonymous_client.post("/auth/register", json=NEW)
    assert anonymous_client.post("/auth/register", json={**NEW, "full_name": "Autre Nom"}).status_code == 409


def test_register_validates_the_fields(anonymous_client):
    assert anonymous_client.post("/auth/register", json={**NEW, "password": "court"}).status_code == 422
    assert anonymous_client.post("/auth/register", json={**NEW, "email": "pas-un-email"}).status_code == 422


def test_visitor_cannot_reserve(anonymous_client):
    room = anonymous_client.get("/rooms").json()[0]
    response = anonymous_client.post("/reservations", json={
        "room_id": room["id"], "reservation_date": tomorrow(), "start_time": "09:00:00",
        "end_time": "10:00:00", "purpose": "Réunion",
    })
    assert response.status_code == 401
    assert response.json()["detail"] == "Connexion requise."


def test_visitor_cannot_cancel(anonymous_client):
    assert anonymous_client.delete("/reservations/1").status_code == 401


def test_visitor_can_still_see_rooms_and_slots(anonymous_client):
    room = anonymous_client.get("/rooms").json()[0]
    assert anonymous_client.get(f"/rooms/{room['id']}/availability", params={"date": tomorrow()}).status_code == 200


def test_invalid_token_is_refused(anonymous_client):
    response = anonymous_client.get("/auth/me", headers={"Authorization": "Bearer pas-un-jeton"})
    assert response.status_code == 401