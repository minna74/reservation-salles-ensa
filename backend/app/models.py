"""Schéma de la base : source unique (les tables sont créées au démarrage de l'API)."""
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text, Time, func, text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Room(Base):
    __tablename__ = "rooms"
    __table_args__ = (CheckConstraint("capacity > 0", name="ck_rooms_capacity_positive"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    equipment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="room")


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_reservations_time_order"),
        CheckConstraint("status IN ('confirmed', 'cancelled')", name="ck_reservations_status"),
        Index("ix_reservations_room_date", "room_id", "reservation_date"),
        # SCRUM-34 : la base elle-même refuse deux réservations confirmées qui se chevauchent
        # sur la même salle, même si deux demandes arrivent au même moment.
        # « = » : même salle ; « && » : les plages horaires se recouvrent.
        # Une plage [début, fin) n'inclut pas sa fin : 09:00-10:00 et 10:00-11:00 restent permises.
        # PostgreSQL uniquement (extension btree_gist, créée au démarrage dans main.py).
        ExcludeConstraint(
            ("room_id", "="),
            (text("tsrange(reservation_date + start_time, reservation_date + end_time)"), "&&"),
            name="ex_reservations_no_overlap",
            using="gist",
            where=text("status = 'confirmed'"),
        ).ddl_if(dialect="postgresql"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), nullable=False)
    reservation_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    user_name: Mapped[str] = mapped_column(String(120), nullable=False)
    purpose: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="confirmed", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    room: Mapped[Room] = relationship(back_populates="reservations")
