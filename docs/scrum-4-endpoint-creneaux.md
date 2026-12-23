# SCRUM-4 : endpoint des créneaux (17 décembre 2026)

## Périmètre
Uniquement `GET /rooms/{room_id}/slots?date=AAAA-MM-JJ`. Il utilise `Room`, `Reservation` et `get_db` déjà présents ; il ne crée ni ne modifie aucune table.

## Fichiers
- `backend/app/routers/rooms.py` : l'endpoint.
- `backend/app/slots.py` : liste des créneaux. Supposition : 10 créneaux d'une heure, 8h à 18h. À confirmer.
- `backend/tests/test_slots.py` : 10 tests qui utilisent la fixture `client` de `conftest.py`.

## Réponses
200 : créneaux free/occupied, avec un message si tout est occupé. 400 : date passée. 404 : salle inconnue ou inactive. 422 : date absente ou invalide. Une réservation `cancelled` libère le créneau.

## Intégration
Dans `main.py` : `from app.routers import rooms` puis `app.include_router(rooms.router)`.

## Revue de `models.py` (à poster en commentaire sur SCRUM-22, aucun point bloquant)
- Bon : types Date/Time, clé étrangère, nom de salle unique, statut par défaut `confirmed`, `created_at`.
- À corriger : pas de contrainte sur `status` (une faute de frappe passe), pas de contrainte fin > début, `Mapped[object]` à remplacer par `Mapped[date]` et `Mapped[time]`, `datetime.utcnow` obsolète en Python 3.12, index utile sur (room_id, reservation_date).

## Non testé
PostgreSQL et Docker. Les tests ont tourné sur SQLite avec une reconstitution de `database.py` et `main.py`, pas avec les vrais.