"""Données de démonstration : insérées une seule fois, si la table des salles est vide."""
from sqlalchemy.orm import Session

from .models import Room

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
