"""Réservations : création avec contrôle « créneau libre » (SCRUM-5), protection contre les
chevauchements (SCRUM-6), annulation (SCRUM-13). Réserver et annuler demandent une connexion
(SCRUM-11) ; seul l'auteur d'une réservation peut l'annuler."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import rules
from ..database import get_db
from ..deps import get_current_user
from ..models import Reservation, Room, User
from ..schemas import ReservationCreate, ReservationOut

router = APIRouter(prefix="/reservations", tags=["Réservations"])

CONFLICT_MESSAGE = "Ce créneau est déjà réservé pour cette salle. Choisissez un autre créneau."
OVERLAP_CONSTRAINT = "ex_reservations_no_overlap"


def find_conflict(db: Session, payload: ReservationCreate) -> Reservation | None:
    """Réservation confirmée qui chevauche la plage demandée, s'il y en a une.

    Deux plages se chevauchent si l'une commence avant la fin de l'autre et finit après
    son début : 09:00-11:00 et 10:00-12:00 se chevauchent, 09:00-10:00 et 10:00-11:00 non.
    """
    return (
        db.query(Reservation)
        .filter(
            Reservation.room_id == payload.room_id,
            Reservation.reservation_date == payload.reservation_date,
            Reservation.status == "confirmed",
            Reservation.start_time < payload.end_time,
            Reservation.end_time > payload.start_time,
        )
        .first()
    )


@router.post("", response_model=ReservationOut, status_code=status.HTTP_201_CREATED)
def create_reservation(
    payload: ReservationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # 1. Règles de temps : pas dans le passé, dans les horaires, sur des heures pleines.
    if payload.reservation_date < rules.today_local():
        raise HTTPException(status_code=400, detail="Une réservation ne peut pas être faite dans le passé.")
    if rules.slot_has_ended(payload.reservation_date, payload.end_time):
        raise HTTPException(status_code=400, detail="Ce créneau est déjà terminé.")
    error = rules.window_error(payload.start_time, payload.end_time)
    if error:
        raise HTTPException(status_code=400, detail=error)

    # 2. La salle doit exister et être active.
    room = db.query(Room).filter(Room.id == payload.room_id, Room.is_active.is_(True)).first()
    if not room:
        raise HTTPException(status_code=404, detail="Salle introuvable ou inactive.")

    # 3. Contrôle « créneau libre » côté API : message clair dans le cas courant.
    if find_conflict(db, payload):
        raise HTTPException(status_code=409, detail=CONFLICT_MESSAGE)

    # 4. Enregistrement au nom de l'utilisateur connecté. Si deux demandes arrivent en même
    #    temps, la contrainte PostgreSQL (SCRUM-34) refuse la seconde : on répond 409, pas 500.
    reservation = Reservation(
        **payload.model_dump(), user_id=user.id, user_name=user.full_name, status="confirmed",
    )
    db.add(reservation)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if OVERLAP_CONSTRAINT in str(exc.orig):
            raise HTTPException(status_code=409, detail=CONFLICT_MESSAGE) from exc
        raise
    db.refresh(reservation)
    return reservation


@router.get("/me", response_model=list[ReservationOut])
def my_reservations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Réservations de l'utilisateur connecté, par date puis par heure (SCRUM-12)."""
    return (
        db.query(Reservation)
        .filter(Reservation.user_id == user.id)
        .order_by(Reservation.reservation_date, Reservation.start_time)
        .all()
    )


@router.delete("/{reservation_id}", response_model=ReservationOut)
def cancel_reservation(
    reservation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Annuler une réservation (SCRUM-13). La ligne est gardée avec le statut « cancelled » :
    la contrainte anti-chevauchement ne compte que les réservations confirmées, donc le
    créneau redevient réservable."""
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Réservation introuvable.")
    if reservation.user_id != user.id:
        raise HTTPException(status_code=403, detail="Seul l'auteur de la réservation peut l'annuler.")
    if reservation.status == "cancelled":
        raise HTTPException(status_code=409, detail="Cette réservation est déjà annulée.")
    reservation.status = "cancelled"
    db.commit()
    db.refresh(reservation)
    return reservation