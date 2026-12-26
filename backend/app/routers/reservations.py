"""Réservations : création avec contrôle « créneau libre » (SCRUM-28 / SCRUM-5)
et protection contre les chevauchements (SCRUM-6 : SCRUM-34 et SCRUM-35)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import rules
from ..database import get_db
from ..models import Reservation, Room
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
def create_reservation(payload: ReservationCreate, db: Session = Depends(get_db)):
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

    # 4. Enregistrement. Si deux demandes arrivent en même temps, elles peuvent toutes les
    #    deux passer l'étape 3 ; la contrainte PostgreSQL (SCRUM-34) refuse alors la seconde,
    #    et on la transforme en la même erreur 409 au lieu d'une erreur 500 (SCRUM-35).
    reservation = Reservation(**payload.model_dump(), status="confirmed")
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


@router.get("", response_model=list[ReservationOut])
def list_reservations(user_name: str, db: Session = Depends(get_db)):
    """Réservations d'une personne, par date puis par heure (sert à annuler depuis l'écran)."""
    return (
        db.query(Reservation)
        .filter(Reservation.user_name == user_name)
        .order_by(Reservation.reservation_date, Reservation.start_time)
        .all()
    )


@router.delete("/{reservation_id}", response_model=ReservationOut)
def cancel_reservation(reservation_id: int, db: Session = Depends(get_db)):
    """Annuler une réservation (SCRUM-13). La ligne est gardée avec le statut « cancelled » :
    la contrainte anti-chevauchement ne compte que les réservations confirmées, donc le
    créneau redevient réservable."""
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Réservation introuvable.")
    if reservation.status == "cancelled":
        raise HTTPException(status_code=409, detail="Cette réservation est déjà annulée.")
    reservation.status = "cancelled"
    db.commit()
    db.refresh(reservation)
    return reservation
