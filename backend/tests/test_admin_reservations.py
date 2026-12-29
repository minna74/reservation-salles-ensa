from datetime import date, time, timedelta

from app.models import Reservation
from tests.conftest import TestingSessionLocal

DAY_1 = date.today() + timedelta(days=5)
DAY_2 = date.today() + timedelta(days=6)


def add(room_id, day, start, end, name, status="confirmed"):
    with TestingSessionLocal() as db:
        db.add(Reservation(
            room_id=room_id, reservation_date=day, start_time=time(start), end_time=time(end),
            user_name=name, purpose="Conférence", status=status,
        ))
        db.commit()


def rooms(admin_client):
    return [room["id"] for room in admin_client.get("/rooms").json()]


def test_empty_list(admin_client):
    response = admin_client.get("/admin/reservations")
    assert response.status_code == 200
    assert response.json() == []


def test_lists_everyone_sorted_with_room_name(admin_client):
    room_a, room_b = rooms(admin_client)[:2]
    add(room_b, DAY_2, 9, 10, "Hawa")
    add(room_a, DAY_1, 14, 16, "Adam")
    add(room_a, DAY_1, 9, 11, "Fatima")
    data = admin_client.get("/admin/reservations").json()
    assert [(r["user_name"], r["reservation_date"]) for r in data] == [
        ("Fatima", DAY_1.isoformat()), ("Adam", DAY_1.isoformat()), ("Hawa", DAY_2.isoformat()),
    ]
    assert all(r["room_name"] for r in data)


def test_filters_by_room_date_and_status(admin_client):
    room_a, room_b = rooms(admin_client)[:2]
    add(room_a, DAY_1, 9, 10, "Fatima")
    add(room_b, DAY_1, 9, 10, "Hawa")
    add(room_a, DAY_2, 9, 10, "Adam", status="cancelled")
    by_room = admin_client.get(f"/admin/reservations?room_id={room_a}").json()
    assert {r["user_name"] for r in by_room} == {"Fatima", "Adam"}
    by_date = admin_client.get(f"/admin/reservations?reservation_date={DAY_1.isoformat()}").json()
    assert {r["user_name"] for r in by_date} == {"Fatima", "Hawa"}
    cancelled = admin_client.get("/admin/reservations?status=cancelled").json()
    assert [r["user_name"] for r in cancelled] == ["Adam"]


def test_invalid_status_is_refused(admin_client):
    assert admin_client.get("/admin/reservations?status=perdu").status_code == 422


def test_admin_routes_refuse_a_normal_user(client):
    assert client.get("/admin/reservations").status_code == 403


def test_admin_routes_refuse_a_visitor(anonymous_client):
    assert anonymous_client.get("/admin/reservations").status_code == 401