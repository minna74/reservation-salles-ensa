from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import rules
from ..config import CLOSE_TIME, OPEN_TIME, SLOT_MINUTES
from ..database import get_db
from ..models import Reservation, Room
from ..schemas import SlotOut

router = APIRouter(tags=["Disponibilités"])


@router.get("/rooms/{room_id}/availability", response_model=list[SlotOut])
def room_availability(
    room_id: int,
    date_value: date = Query(alias="date"),
    db: Session = Depends(get_db),
):
    room = db.query(Room).filter(Room.id == room_id, Room.is_active.is_(True)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Salle introuvable ou inactive.")
    if date_value < rules.today_local():
        raise HTTPException(status_code=400, detail="Impossible de consulter une date passée.")

    reservations = (
        db.query(Reservation)
        .filter(
            Reservation.room_id == room_id,
            Reservation.reservation_date == date_value,
            Reservation.status == "confirmed",
        )
        .all()
    )

    slots = []
    step = timedelta(minutes=SLOT_MINUTES)
    current = datetime.combine(date_value, OPEN_TIME)
    closing = datetime.combine(date_value, CLOSE_TIME)
    while current < closing:
        slot_start = current.time()
        slot_end = (current + step).time()
        occupying = next(
            (r for r in reservations if r.start_time < slot_end and r.end_time > slot_start),
            None,
        )
        if occupying:
            status = "occupied"
        elif rules.slot_has_ended(date_value, slot_end):
            status = "past"
        else:
            status = "free"
        slots.append({
            "start_time": slot_start,
            "end_time": slot_end,
            "status": status,
            "reservation_id": occupying.id if occupying else None,
        })
        current += step
    return slots
