from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from .. import rules
from ..models import Reservation, Room, User
from ..schemas import RoomCreate, RoomOut, RoomUpdate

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


def _active_room_or_404(db: Session, room_id: int) -> Room:
    room = db.query(Room).filter(Room.id == room_id, Room.is_active.is_(True)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Salle introuvable ou inactive.")
    return room


@router.put("/{room_id}", response_model=RoomOut)
def update_room(
    room_id: int,
    payload: RoomUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Modifier une salle (SCRUM-15) : nom, capacité, emplacement, équipements. Nom unique."""
    room = _active_room_or_404(db, room_id)
    duplicate = (
        db.query(Room)
        .filter(func.lower(Room.name) == payload.name.lower(), Room.id != room_id)
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Une salle porte déjà ce nom.")
    for field, value in payload.model_dump().items():
        setattr(room, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Une salle porte déjà ce nom.") from exc
    db.refresh(room)
    return room


@router.delete("/{room_id}", response_model=RoomOut)
def delete_room(
    room_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Supprimer une salle (SCRUM-15).

    Refusé s'il reste des réservations confirmées à venir. Sinon la salle est retirée du
    catalogue (désactivée) : l'historique des réservations passées est conservé.
    """
    room = _active_room_or_404(db, room_id)
    now = rules.now_local()
    upcoming = (
        db.query(Reservation)
        .filter(
            Reservation.room_id == room_id,
            Reservation.status == "confirmed",
            or_(
                Reservation.reservation_date > now.date(),
                and_(Reservation.reservation_date == now.date(), Reservation.end_time > now.time()),
            ),
        )
        .count()
    )
    if upcoming:
        raise HTTPException(
            status_code=409,
            detail=f"Impossible de supprimer cette salle : {upcoming} réservation(s) à venir. "
            "Annulez-les d'abord.",
        )
    room.is_active = False
    db.commit()
    db.refresh(room)
    return room
