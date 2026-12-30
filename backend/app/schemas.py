from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RoomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    capacity: int
    location: str
    equipment: str
    is_active: bool


class RoomCreate(BaseModel):
    """Ajout d'une salle par l'administrateur (SCRUM-14)."""
    name: str = Field(min_length=2, max_length=120)
    capacity: int = Field(gt=0, le=1000)
    location: str = Field(min_length=2, max_length=160)
    equipment: str = Field(default="", max_length=500)

    @field_validator("name", "location", "equipment")
    @classmethod
    def strip_text(cls, value: str, info):
        value = value.strip()
        if info.field_name in ("name", "location") and len(value) < 2:
            raise ValueError("Ce champ est obligatoire (2 caractères minimum).")
        return value


class RoomUpdate(RoomCreate):
    """Modification d'une salle par l'administrateur (SCRUM-15) : mêmes règles que l'ajout."""


class ReservationCreate(BaseModel):
    room_id: int
    reservation_date: date
    start_time: time
    end_time: time
    purpose: str = Field(min_length=2, max_length=255)

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.end_time <= self.start_time:
            raise ValueError("L'heure de fin doit être postérieure à l'heure de début.")
        return self


EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(pattern=EMAIL_PATTERN, max_length=160)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(max_length=160)
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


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
    room_name: str


class SlotOut(BaseModel):
    start_time: time
    end_time: time
    # free : réservable, occupied : déjà réservé, past : créneau terminé
    status: Literal["free", "occupied", "past"]
    reservation_id: int | None = None