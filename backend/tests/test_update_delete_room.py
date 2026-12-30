"""SCRUM-15 : l'administrateur modifie ou supprime une salle."""
from datetime import date, time

from app.models import Reservation, Room

from .conftest import TestingSessionLocal

CHANGES = {"name": "Salle A101 rénovée", "capacity": 35, "location": "Bâtiment A — RDC", "equipment": "Écran tactile"}


def room_id(name="Salle test A"):
    with TestingSessionLocal() as db:
        return db.query(Room).filter(Room.name == name).one().id


def add_reservation(rid, day, start, end, status="confirmed"):
    with TestingSessionLocal() as db:
        db.add(Reservation(room_id=rid, reservation_date=day, start_time=start, end_time=end,
                           user_name="Test", purpose="Cours", status=status))
        db.commit()


# --- Modifier ---------------------------------------------------------------

def test_admin_updates_name_capacity_and_location(admin_client):
    rid = room_id()
    response = admin_client.put(f"/rooms/{rid}", json=CHANGES)
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Salle A101 rénovée"
    assert body["capacity"] == 35
    assert body["location"] == "Bâtiment A — RDC"
    names = [room["name"] for room in admin_client.get("/rooms").json()]
    assert "Salle A101 rénovée" in names and "Salle test A" not in names


def test_update_keeps_the_same_name_allowed(admin_client):
    rid = room_id()
    response = admin_client.put(f"/rooms/{rid}", json={**CHANGES, "name": "Salle test A"})
    assert response.status_code == 200


def test_update_refuses_a_name_used_by_another_room(admin_client):
    rid = room_id()
    response = admin_client.put(f"/rooms/{rid}", json={**CHANGES, "name": "salle TEST b"})
    assert response.status_code == 409
    assert response.json()["detail"] == "Une salle porte déjà ce nom."


def test_update_checks_required_fields(admin_client):
    rid = room_id()
    assert admin_client.put(f"/rooms/{rid}", json={**CHANGES, "capacity": 0}).status_code == 422
    assert admin_client.put(f"/rooms/{rid}", json={**CHANGES, "name": " "}).status_code == 422


def test_update_unknown_room_is_404(admin_client):
    assert admin_client.put("/rooms/9999", json=CHANGES).status_code == 404


def test_only_admin_can_update(client, anonymous_client):
    rid = room_id()
    assert client.put(f"/rooms/{rid}", json=CHANGES).status_code == 403
    assert anonymous_client.put(f"/rooms/{rid}", json=CHANGES).status_code == 401


# --- Supprimer --------------------------------------------------------------

def test_admin_deletes_a_room_without_upcoming_reservations(admin_client, freeze_now):
    freeze_now(2026, 12, 30, 9)
    rid = room_id()
    add_reservation(rid, date(2026, 12, 20), time(9), time(10))  # passée : n'empêche pas
    add_reservation(rid, date(2027, 1, 5), time(9), time(10), status="cancelled")  # annulée
    response = admin_client.delete(f"/rooms/{rid}")
    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert all(room["id"] != rid for room in admin_client.get("/rooms").json())
    assert admin_client.get(f"/rooms/{rid}").status_code == 404


def test_delete_is_refused_with_an_upcoming_reservation(admin_client, freeze_now):
    freeze_now(2026, 12, 30, 9)
    rid = room_id()
    add_reservation(rid, date(2027, 1, 5), time(9), time(11))
    response = admin_client.delete(f"/rooms/{rid}")
    assert response.status_code == 409
    assert "réservation(s) à venir" in response.json()["detail"]
    assert any(room["id"] == rid for room in admin_client.get("/rooms").json())


def test_delete_is_refused_for_a_reservation_later_today(admin_client, freeze_now):
    freeze_now(2026, 12, 30, 9)
    rid = room_id()
    add_reservation(rid, date(2026, 12, 30), time(14), time(16))
    assert admin_client.delete(f"/rooms/{rid}").status_code == 409


def test_only_admin_can_delete(client, anonymous_client):
    rid = room_id()
    assert client.delete(f"/rooms/{rid}").status_code == 403
    assert anonymous_client.delete(f"/rooms/{rid}").status_code == 401


def test_delete_unknown_room_is_404(admin_client):
    assert admin_client.delete("/rooms/9999").status_code == 404
