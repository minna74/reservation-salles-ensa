from datetime import date as date_type
from datetime import time
from typing import Literal
 
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
 
from app.database import get_db
from app.models import Reservation, Room
from app.slots import SLOTS, STATUS_CONFIRMED
 
router = APIRouter(prefix="/rooms", tags=["rooms"])
 
 
class SlotItem(BaseModel):
    start_time: time
    end_time: time
    status: Literal["free", "occupied"]
    reservation_id: int | None = None
 
 
class SlotsResponse(BaseModel):
    room_id: int
    date: date_type
    slots: list[SlotItem]
    message: str | None = None  # renseigné si aucun créneau n'est libre
 
 
@router.get("/{room_id}/slots", response_model=SlotsResponse)
def get_room_slots(
    room_id: int,
    day: date_type = Query(alias="date", description="Date au format AAAA-MM-JJ"),
    db: Session = Depends(get_db),
):
    room = db.get(Room, room_id)
    if room is None or not room.is_active:
        raise HTTPException(status_code=404, detail="Salle introuvable.")
 
    if day < date_type.today():
        raise HTTPException(
            status_code=400,
            detail="La date choisie est passée : choisissez une date à venir.",
        )
 
    # Seules les réservations confirmées bloquent un créneau
    reservations = db.scalars(
        select(Reservation).where(
            Reservation.room_id == room_id,
            Reservation.reservation_date == day,
            Reservation.status == STATUS_CONFIRMED,
        )
    ).all()
 
    slots: list[SlotItem] = []
    for start, end in SLOTS:
        taken = next(
            (r for r in reservations if r.start_time < end and r.end_time > start), None
        )
        slots.append(SlotItem(
            start_time=start, end_time=end,
            status="occupied" if taken else "free",
            reservation_id=taken.id if taken else None,
        ))
 
    message = None
    if all(s.status == "occupied" for s in slots):
        message = "Aucun créneau disponible pour cette salle à cette date."
    return SlotsResponse(room_id=room_id, date=day, slots=slots, message=message)
 