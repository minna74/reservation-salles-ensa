from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import Room, User
from ..schemas import RoomCreate, RoomOut

router = APIRouter(prefix="/rooms", tags=["Salles"])


@router.get("", response_model=list[RoomOut])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(Room).filter(Room.is_active.is_(True)).order_by(Room.name).all()


@router.post("", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
def create_room(
    payload: RoomCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Ajouter une salle (SCRUM-14) : réservé à l'administrateur, nom unique."""
    if db.query(Room).filter(func.lower(Room.name) == payload.name.lower()).first():
        raise HTTPException(status_code=409, detail="Une salle porte déjà ce nom.")
    room = Room(**payload.model_dump())
    db.add(room)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Une salle porte déjà ce nom.") from exc
    db.refresh(room)
    return room


@router.get("/{room_id}", response_model=RoomOut)
def get_room(room_id: int, db: Session = Depends(get_db)):
    room = db.query(Room).filter(Room.id == room_id, Room.is_active.is_(True)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Salle introuvable ou inactive.")
    return room