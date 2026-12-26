"""SCRUM-34 / SCRUM-35 : la base refuse les chevauchements, et l'API répond 409 (jamais 500).

Ces tests écrivent directement en base, sans passer par le contrôle de l'API, pour simuler
deux demandes arrivées au même moment. Ils ne tournent que sur PostgreSQL.
"""
from datetime import date, time, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Reservation, Room
from app.routers import reservations as reservations_router
from tests.conftest import IS_SQLITE, TestingSessionLocal

pytestmark = pytest.mark.skipif(IS_SQLITE, reason="contrainte PostgreSQL : lancer avec TEST_DATABASE_URL")

DAY = date.today() + timedelta(days=3)


def add(db, room_id, start, end, status="confirmed"):
    db.add(Reservation(
        room_id=room_id, reservation_date=DAY, start_time=time(start), end_time=time(end),
        user_name="Test", purpose="Contrainte", status=status,
    ))
    db.commit()


def room_ids(db):
    return [room.id for room in db.query(Room).order_by(Room.id)]


def test_database_rejects_overlap(db_engine):
    with TestingSessionLocal() as db:
        room = room_ids(db)[0]
        add(db, room, 9, 11)
        with pytest.raises(IntegrityError, match="ex_reservations_no_overlap"):
            add(db, room, 10, 12)


def test_database_allows_adjacent_other_room_and_cancelled(db_engine):
    with TestingSessionLocal() as db:
        room_a, room_b = room_ids(db)
        add(db, room_a, 9, 10)
        add(db, room_a, 10, 11)          # se touchent sans se chevaucher
        add(db, room_b, 9, 10)           # autre salle
        add(db, room_a, 14, 15, status="cancelled")
        add(db, room_a, 14, 15)          # une réservation annulée ne bloque pas


def test_api_returns_409_when_database_refuses(client, monkeypatch):
    """Si le contrôle de l'API laisse passer (deux demandes simultanées), la contrainte prend
    le relais et l'utilisateur reçoit 409 avec un message clair."""
    with TestingSessionLocal() as db:
        room = room_ids(db)[0]
        add(db, room, 9, 11)
    monkeypatch.setattr(reservations_router, "find_conflict", lambda db, payload: None)
    response = client.post("/reservations", json={
        "room_id": room, "reservation_date": DAY.isoformat(), "start_time": "10:00:00",
        "end_time": "12:00:00", "user_name": "Fatima", "purpose": "Test simultané",
    })
    assert response.status_code == 409
    assert "déjà réservé" in response.json()["detail"]
