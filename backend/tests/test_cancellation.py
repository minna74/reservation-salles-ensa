from datetime import date, timedelta


def tomorrow():
    return (date.today() + timedelta(days=1)).isoformat()


def create(client, room_id, start="11:00:00", end="12:00:00"):
    return client.post("/reservations", json={
        "room_id": room_id, "reservation_date": tomorrow(), "start_time": start, "end_time": end,
        "user_name": "Fatima", "purpose": "Réunion",
    }).json()


def test_cancel_reservation_success(client):
    room = client.get("/rooms").json()[0]
    reservation = create(client, room["id"])
    cancelled = client.delete(f"/reservations/{reservation['id']}")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_cancel_unknown_reservation(client):
    assert client.delete("/reservations/99999").status_code == 404


def test_cancel_twice_is_refused(client):
    room = client.get("/rooms").json()[0]
    reservation = create(client, room["id"])
    client.delete(f"/reservations/{reservation['id']}")
    assert client.delete(f"/reservations/{reservation['id']}").status_code == 409


def test_slot_can_be_booked_again_after_cancellation(client):
    room = client.get("/rooms").json()[0]
    reservation = create(client, room["id"])
    client.delete(f"/reservations/{reservation['id']}")
    again = create(client, room["id"])
    assert again["status"] == "confirmed"
