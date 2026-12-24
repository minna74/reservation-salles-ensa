"""SCRUM-37 : deux demandes de réservation envoyées en même temps pour le même créneau.

On force la situation la plus dangereuse : les deux demandes passent le contrôle
« créneau libre » de l'API avant que l'une d'elles soit enregistrée. Seule la contrainte
PostgreSQL (SCRUM-34) peut alors empêcher la double réservation.
Résultat attendu : une demande acceptée (201), l'autre refusée (409), une seule ligne en base.
"""
import threading
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import Reservation
from app.routers import reservations as reservations_router
from tests.conftest import IS_SQLITE, TestingSessionLocal

pytestmark = pytest.mark.skipif(IS_SQLITE, reason="contrainte PostgreSQL : lancer avec TEST_DATABASE_URL")

DAY = (date.today() + timedelta(days=4)).isoformat()


def send_in_parallel(requests_to_send, monkeypatch):
    """Envoie les demandes dans des fils séparés, bloqués ensemble juste après le contrôle."""
    original_check = reservations_router.find_conflict
    barrier = threading.Barrier(len(requests_to_send), timeout=10)

    def check_then_wait(db, payload):
        conflict = original_check(db, payload)
        barrier.wait()  # toutes les demandes ont fait le contrôle : aucune n'a encore enregistré
        return conflict

    monkeypatch.setattr(reservations_router, "find_conflict", check_then_wait)

    results = [None] * len(requests_to_send)

    def send(index, body):
        results[index] = TestClient(app).post("/reservations", json=body)

    threads = [threading.Thread(target=send, args=(i, body)) for i, body in enumerate(requests_to_send)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    return results


def body(room_id, start, end, name):
    return {
        "room_id": room_id, "reservation_date": DAY, "start_time": start, "end_time": end,
        "user_name": name, "purpose": "Test simultané",
    }


def confirmed_count(room_id):
    with TestingSessionLocal() as db:
        return db.query(Reservation).filter(
            Reservation.room_id == room_id,
            Reservation.reservation_date == date.fromisoformat(DAY),
            Reservation.status == "confirmed",
        ).count()


def test_same_slot_at_the_same_time_only_one_wins(client, monkeypatch):
    room = client.get("/rooms").json()[0]["id"]
    results = send_in_parallel(
        [body(room, "09:00:00", "10:00:00", "Hawa"), body(room, "09:00:00", "10:00:00", "Fatima")],
        monkeypatch,
    )
    assert sorted(r.status_code for r in results) == [201, 409]
    refused = next(r for r in results if r.status_code == 409)
    assert "déjà réservé" in refused.json()["detail"]
    assert confirmed_count(room) == 1


def test_overlapping_slots_at_the_same_time_only_one_wins(client, monkeypatch):
    room = client.get("/rooms").json()[0]["id"]
    results = send_in_parallel(
        [body(room, "09:00:00", "11:00:00", "Hawa"), body(room, "10:00:00", "12:00:00", "Fatima")],
        monkeypatch,
    )
    assert sorted(r.status_code for r in results) == [201, 409]
    assert confirmed_count(room) == 1


def test_different_rooms_at_the_same_time_both_win(client, monkeypatch):
    room_a, room_b = [r["id"] for r in client.get("/rooms").json()[:2]]
    results = send_in_parallel(
        [body(room_a, "09:00:00", "10:00:00", "Hawa"), body(room_b, "09:00:00", "10:00:00", "Fatima")],
        monkeypatch,
    )
    assert [r.status_code for r in results] == [201, 201]
