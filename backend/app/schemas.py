from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RoomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    capacity: int
    location: str
    equipment: str
    is_active: bool


class ReservationCreate(BaseModel):
    room_id: int
    reservation_date: date
    start_time: time
    end_time: time
    user_name: str = Field(min_length=2, max_length=120)
    purpose: str = Field(min_length=2, max_length=255)

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.end_time <= self.start_time:
            raise ValueError("L'heure de fin doit être postérieure à l'heure de début.")
        return self


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    room_id: int
    reservation_date: date
    start_time: time
    end_time: time
    user_name: str
    purpose: str
    status: str


class AdminReservationOut(ReservationOut):
    """Réservation vue par l'administrateur : avec le nom de la salle (SCRUM-16)."""
    room_name: str


class SlotOut(BaseModel):
    start_time: time
    end_time: time
    # free : réservable, occupied : déjà réservé, past : créneau terminé
    status: Literal["free", "occupied", "past"]
    reservation_id: int | None = None
