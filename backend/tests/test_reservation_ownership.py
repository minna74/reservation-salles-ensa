"""SCRUM-11 : la réservation est au nom de l'utilisateur connecté, et seul l'auteur peut l'annuler."""
from datetime import date, timedelta


def tomorrow():
    return (date.today() + timedelta(days=1)).isoformat()


def book(client, room_id, headers=None, start="09:00:00", end="10:00:00"):
    return client.post("/reservations", headers=headers or {}, json={
        "room_id": room_id, "reservation_date": tomorrow(), "start_time": start,
        "end_time": end, "purpose": "Travail de groupe",
    })


def test_reservation_is_made_in_the_name_of_the_logged_user(client):
    room = client.get("/rooms").json()[0]
    reservation = book(client, room["id"]).json()
    assert reservation["user_name"] == "Étudiant Test"


def test_a_name_sent_by_the_client_is_ignored(client):
    room = client.get("/rooms").json()[0]
    response = client.post("/reservations", json={
        "room_id": room["id"], "reservation_date": tomorrow(), "start_time": "09:00:00",
        "end_time": "10:00:00", "purpose": "Test", "user_name": "Usurpateur",
    })
    assert response.json()["user_name"] == "Étudiant Test"


def test_author_can_cancel(client):
    room = client.get("/rooms").json()[0]
    reservation = book(client, room["id"]).json()
    assert client.delete(f"/reservations/{reservation['id']}").status_code == 200


def test_another_user_cannot_cancel(client, other_user_headers):
    room = client.get("/rooms").json()[0]
    reservation = book(client, room["id"]).json()
    response = client.delete(f"/reservations/{reservation['id']}", headers=other_user_headers)
    assert response.status_code == 403
    assert "auteur" in response.json()["detail"]
    mine = client.get("/reservations/me").json()
    assert mine[0]["status"] == "confirmed"


def test_my_reservations_requires_login(anonymous_client):
    assert anonymous_client.get("/reservations/me").status_code == 401