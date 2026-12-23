from datetime import date, timedelta


def tomorrow():
    return (date.today() + timedelta(days=1)).isoformat()


def payload(room_id, start="09:00:00", end="10:00:00", day=None, name="Hawa"):
    return {
        "room_id": room_id,
        "reservation_date": day or tomorrow(),
        "start_time": start,
        "end_time": end,
        "user_name": name,
        "purpose": "Travail de groupe",
    }


def first_room(client):
    return client.get("/rooms").json()[0]


def test_create_reservation_success(client):
    response = client.post("/reservations", json=payload(first_room(client)["id"]))
    assert response.status_code == 201
    assert response.json()["status"] == "confirmed"


def test_prevent_overlapping_reservation(client):
    room = first_room(client)
    first = client.post("/reservations", json=payload(room["id"], "09:00:00", "11:00:00"))
    second = client.post("/reservations", json=payload(room["id"], "10:00:00", "12:00:00"))
    assert first.status_code == 201
    assert second.status_code == 409


def test_adjacent_reservations_are_allowed(client):
    room = first_room(client)
    assert client.post("/reservations", json=payload(room["id"], "09:00:00", "10:00:00")).status_code == 201
    assert client.post("/reservations", json=payload(room["id"], "10:00:00", "11:00:00")).status_code == 201


def test_same_slot_in_another_room_is_allowed(client):
    rooms = client.get("/rooms").json()
    assert client.post("/reservations", json=payload(rooms[0]["id"])).status_code == 201
    assert client.post("/reservations", json=payload(rooms[1]["id"])).status_code == 201


def test_rejects_outside_opening_hours(client):
    room = first_room(client)
    assert client.post("/reservations", json=payload(room["id"], "07:00:00", "08:00:00")).status_code == 400
    assert client.post("/reservations", json=payload(room["id"], "17:00:00", "19:00:00")).status_code == 400
    assert client.post("/reservations", json=payload(room["id"], "17:00:00", "18:30:00")).status_code == 400


def test_rejects_times_not_on_the_hour(client):
    room = first_room(client)
    assert client.post("/reservations", json=payload(room["id"], "09:30:00", "10:30:00")).status_code == 400


def test_rejects_end_before_start(client):
    room = first_room(client)
    assert client.post("/reservations", json=payload(room["id"], "11:00:00", "10:00:00")).status_code == 422


def test_rejects_past_date(client):
    room = first_room(client)
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    assert client.post("/reservations", json=payload(room["id"], day=yesterday)).status_code == 400


def test_rejects_slot_already_ended_today(client, freeze_now):
    freeze_now(2030, 1, 10, 10, 30)
    room = first_room(client)
    ended = client.post("/reservations", json=payload(room["id"], "09:00:00", "10:00:00", day="2030-01-10"))
    ongoing = client.post("/reservations", json=payload(room["id"], "10:00:00", "11:00:00", day="2030-01-10"))
    assert ended.status_code == 400
    assert ongoing.status_code == 201


def test_unknown_room(client):
    assert client.post("/reservations", json=payload(99999)).status_code == 404


def test_list_reservations_by_user(client):
    room = first_room(client)
    client.post("/reservations", json=payload(room["id"], name="Hawa"))
    client.post("/reservations", json=payload(room["id"], "11:00:00", "12:00:00", name="Fatima"))
    mine = client.get("/reservations", params={"user_name": "Hawa"}).json()
    assert len(mine) == 1 and mine[0]["user_name"] == "Hawa"
