"""Données de démonstration : insérées une seule fois, si la table des salles est vide."""
from sqlalchemy.orm import Session

from .config import ADMIN_EMAIL, ADMIN_NAME, ADMIN_PASSWORD
from .models import Room, User
from .security import hash_password

DEMO_ROOMS = [
    {"name": "Salle A101", "capacity": 30, "location": "Bâtiment A — 1er étage", "equipment": "Vidéoprojecteur, tableau"},
    {"name": "Salle B204", "capacity": 20, "location": "Bâtiment B — 2e étage", "equipment": "Écran, tableau"},
    {"name": "Amphithéâtre", "capacity": 120, "location": "Bâtiment principal", "equipment": "Vidéoprojecteur, sonorisation"},
]


def seed_rooms(db: Session) -> int:
    if db.query(Room).count() > 0:
        return 0
    db.add_all([Room(**room) for room in DEMO_ROOMS])
    db.commit()
    return len(DEMO_ROOMS)


def seed_admin(db: Session) -> bool:
    """Crée le compte administrateur s'il n'existe pas encore (SCRUM-14)."""
    if db.query(User).filter(User.email == ADMIN_EMAIL.lower()).first():
        return False
    db.add(User(
        email=ADMIN_EMAIL.lower(), full_name=ADMIN_NAME,
        password_hash=hash_password(ADMIN_PASSWORD), role="admin",
    ))
    db.commit()
    return True