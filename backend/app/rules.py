"""Règles de temps partagées par les routes (une seule définition, utilisée partout)."""
from datetime import date, datetime, time

from .config import CLOSE_TIME, OPEN_TIME, TIMEZONE


def now_local() -> datetime:
    return datetime.now(TIMEZONE)


def today_local() -> date:
    return now_local().date()


def slot_has_ended(day: date, end: time) -> bool:
    """Vrai si le créneau qui finit à `end` ce jour-là est déjà terminé (heure locale)."""
    now = now_local()
    if day < now.date():
        return True
    return day == now.date() and end <= now.time()


def window_error(start: time, end: time) -> str | None:
    """Message d'erreur si la plage horaire sort des horaires ou n'est pas sur une heure pleine."""
    if start < OPEN_TIME or end > CLOSE_TIME:
        return f"Les réservations sont possibles entre {OPEN_TIME:%H:%M} et {CLOSE_TIME:%H:%M}."
    for value in (start, end):
        if value.minute or value.second or value.microsecond:
            return "Les horaires doivent tomber sur une heure pleine (par exemple 09:00)."
    return None
