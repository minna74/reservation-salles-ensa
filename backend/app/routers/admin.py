"""Administration : consulter toutes les réservations (SCRUM-16).

À faire quand la connexion (SCRUM-11) et le rôle administrateur (SCRUM-14) existeront :
protéger ces routes pour qu'elles soient réservées à l'administrateur.
"""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Reservation, Room
from ..schemas import AdminReservationOut

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/reservations", response_model=list[AdminReservationOut])
def list_all_reservations(
    room_id: int | None = None,
    reservation_date: date | None = None,
    status: Literal["confirmed", "cancelled"] | None = None,
    db: Session = Depends(get_db),
):
    """Toutes les réservations, triées par date, heure puis salle.

    Filtres facultatifs : une salle, une date, un statut (confirmed ou cancelled).
    """
    query = db.query(Reservation, Room.name).join(Room, Reservation.room_id == Room.id)
    if room_id is not None:
        query = query.filter(Reservation.room_id == room_id)
    if reservation_date is not None:
        query = query.filter(Reservation.reservation_date == reservation_date)
    if status is not None:
        query = query.filter(Reservation.status == status)
    rows = query.order_by(Reservation.reservation_date, Reservation.start_time, Room.name).all()
    return [
        AdminReservationOut(
            id=reservation.id,
            room_id=reservation.room_id,
            room_name=room_name,
            reservation_date=reservation.reservation_date,
            start_time=reservation.start_time,
            end_time=reservation.end_time,
            user_name=reservation.user_name,
            purpose=reservation.purpose,
            status=reservation.status,
        )
        for reservation, room_name in rows
    ]
