from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Room
from ..schemas import RoomOut

router = APIRouter(prefix="/rooms", tags=["Salles"])

@router.get("", response_model=list[RoomOut])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(Room).filter(Room.is_active.is_(True)).order_by(Room.name).all()

@router.get("/{room_id}", response_model=RoomOut)
def get_room(room_id: int, db: Session = Depends(get_db)):
    room = db.query(Room).filter(Room.id == room_id, Room.is_active.is_(True)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Salle introuvable ou inactive.")
    return room
