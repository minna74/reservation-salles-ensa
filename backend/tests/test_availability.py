from datetime import date, timedelta


def future_date(days=1):
    return (date.today() + timedelta(days=days)).isoformat()


def first_room(client):
    return client.get("/rooms").json()[0]


def book(client, room_id, day, start, end):
    return client.post("/reservations", json={
        "room_id": room_id, "reservation_date": day, "start_time": start, "end_time": end,
        "user_name": "Hawa", "purpose": "Travail de groupe",
    })


def test_availability_returns_free_slots(client):
    room = first_room(client)
    response = client.get(f"/rooms/{room['id']}/availability", params={"date": future_date(2)})
    assert response.status_code == 200
    assert len(response.json()) == 10
    assert all(slot["status"] == "free" for slot in response.json())


def test_availability_rejects_past_date(client):
    room = first_room(client)
    response = client.get(
        f"/rooms/{room['id']}/availability",
        params={"date": (date.today() - timedelta(days=1)).isoformat()},
    )
    assert response.status_code == 400


def test_availability_unknown_room(client):
    response = client.get("/rooms/99999/availability", params={"date": future_date()})
    assert response.status_code == 404


def test_reserved_slots_are_occupied(client):
    room, day = first_room(client), future_date(2)
    assert book(client, room["id"], day, "09:00:00", "11:00:00").status_code == 201
    slots = client.get(f"/rooms/{room['id']}/availability", params={"date": day}).json()
    status_by_start = {slot["start_time"]: slot["status"] for slot in slots}
    assert status_by_start["09:00:00"] == "occupied"
    assert status_by_start["10:00:00"] == "occupied"
    assert status_by_start["11:00:00"] == "free"


def test_cancelled_reservation_frees_the_slot(client):
    room, day = first_room(client), future_date(2)
    reservation = book(client, room["id"], day, "09:00:00", "10:00:00").json()
    client.delete(f"/reservations/{reservation['id']}")
    slots = client.get(f"/rooms/{room['id']}/availability", params={"date": day}).json()
    assert next(s for s in slots if s["start_time"] == "09:00:00")["status"] == "free"


def test_slots_already_ended_today_are_marked_past(client, freeze_now):
    freeze_now(2030, 1, 10, 10, 30)
    room = first_room(client)
    slots = client.get(f"/rooms/{room['id']}/availability", params={"date": "2030-01-10"}).json()
    status_by_start = {slot["start_time"]: slot["status"] for slot in slots}
    assert status_by_start["08:00:00"] == "past"
    assert status_by_start["09:00:00"] == "past"
    assert status_by_start["10:00:00"] == "free"  # créneau en cours, encore réservable
