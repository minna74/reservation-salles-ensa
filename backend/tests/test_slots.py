"""Tests de SCRUM-4. Utilisent la fixture `client` de tests/conftest.py ."""
from datetime import date, time, timedelta

from app.database import get_db
from app.main import app
from app.models import Reservation, Room

FUTURE = date.today() + timedelta(days=3)


def _session():
    """Session sur la même base de test que la fixture `client`."""
    return next(app.dependency_overrides[get_db]())


def _reserve(room_id, start, end, status="confirmed", day=FUTURE):
    db = _session()
    r = Reservation(room_id=room_id, reservation_date=day, start_time=start,
                    end_time=end, user_name="Test", purpose="Test", status=status)
    db.add(r)
    db.commit()
    rid = r.id
    db.close()
    return rid


def _get(client, room_id=1, day=FUTURE):
    return client.get(f"/rooms/{room_id}/slots", params={"date": day.isoformat()})


def test_jour_libre(client):
    r = _get(client)
    assert r.status_code == 200
    body = r.json()
    assert len(body["slots"]) == 10
    assert all(s["status"] == "free" for s in body["slots"])
    assert body["message"] is None


def test_reservation_de_deux_heures_occupe_deux_creneaux(client):
    rid = _reserve(1, time(10, 0), time(12, 0))
    slots = _get(client).json()["slots"]
    occupes = [s for s in slots if s["status"] == "occupied"]
    assert [s["start_time"] for s in occupes] == ["10:00:00", "11:00:00"]
    assert all(s["reservation_id"] == rid for s in occupes)


def test_reservation_annulee_libere_le_creneau(client):
    _reserve(1, time(8, 0), time(10, 0), status="cancelled")
    assert all(s["status"] == "free" for s in _get(client).json()["slots"])


def test_reservation_d_une_autre_salle_ou_date_ignoree(client):
    _reserve(2, time(8, 0), time(10, 0))
    _reserve(1, time(8, 0), time(10, 0), day=FUTURE + timedelta(days=1))
    assert all(s["status"] == "free" for s in _get(client).json()["slots"])


def test_aucun_creneau_libre_message(client):
    _reserve(1, time(8, 0), time(18, 0))
    body = _get(client).json()
    assert all(s["status"] == "occupied" for s in body["slots"])
    assert body["message"] == "Aucun créneau disponible pour cette salle à cette date."


def test_date_passee_refusee(client):
    r = _get(client, day=date.today() - timedelta(days=1))
    assert r.status_code == 400
    assert "passée" in r.json()["detail"]


def test_aujourd_hui_accepte(client):
    assert _get(client, day=date.today()).status_code == 200


def test_salle_inconnue_404(client):
    assert _get(client, room_id=999).status_code == 404


def test_salle_inactive_404(client):
    db = _session()
    db.get(Room, 2).is_active = False
    db.commit()
    db.close()
    assert _get(client, room_id=2).status_code == 404


def test_date_manquante_ou_invalide_422(client):
    assert client.get("/rooms/1/slots").status_code == 422
    assert client.get("/rooms/1/slots", params={"date": "pas-une-date"}).status_code == 422