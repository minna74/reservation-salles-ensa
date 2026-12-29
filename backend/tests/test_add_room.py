"""SCRUM-14 : l'administrateur ajoute une salle ; les autres n'y ont pas accès."""
NEW_ROOM = {"name": "Salle C301", "capacity": 40, "location": "Bâtiment C — 3e étage", "equipment": "Projecteur"}


def test_admin_adds_a_room_that_then_appears_in_the_list(admin_client):
    created = admin_client.post("/rooms", json=NEW_ROOM)
    assert created.status_code == 201
    assert created.json()["capacity"] == 40
    names = [room["name"] for room in admin_client.get("/rooms").json()]
    assert "Salle C301" in names


def test_equipment_is_optional(admin_client):
    body = {"name": "Salle D1", "capacity": 10, "location": "Bâtiment D"}
    response = admin_client.post("/rooms", json=body)
    assert response.status_code == 201
    assert response.json()["equipment"] == ""


def test_normal_user_cannot_add_a_room(client):
    response = client.post("/rooms", json=NEW_ROOM)
    assert response.status_code == 403
    assert response.json()["detail"] == "Accès réservé à l'administrateur."


def test_visitor_cannot_add_a_room(anonymous_client):
    assert anonymous_client.post("/rooms", json=NEW_ROOM).status_code == 401


def test_duplicate_name_is_refused_even_with_another_case(admin_client):
    admin_client.post("/rooms", json=NEW_ROOM)
    again = admin_client.post("/rooms", json={**NEW_ROOM, "name": "salle c301"})
    assert again.status_code == 409
    assert again.json()["detail"] == "Une salle porte déjà ce nom."


def test_required_fields_are_checked(admin_client):
    assert admin_client.post("/rooms", json={**NEW_ROOM, "capacity": 0}).status_code == 422
    assert admin_client.post("/rooms", json={**NEW_ROOM, "capacity": -5}).status_code == 422
    assert admin_client.post("/rooms", json={**NEW_ROOM, "name": "   "}).status_code == 422
    assert admin_client.post("/rooms", json={**NEW_ROOM, "location": ""}).status_code == 422
    assert admin_client.post("/rooms", json={"capacity": 10}).status_code == 422