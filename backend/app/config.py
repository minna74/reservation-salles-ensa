"""Configuration unique : valeurs lues dans l'environnement, règles métier partagées."""
import os
from datetime import time
from zoneinfo import ZoneInfo

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://reservation:reservation@localhost:5432/reservation",
)
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

# Le serveur tourne en UTC dans Docker : on raisonne en heure locale de l'école.
TIMEZONE = ZoneInfo(os.getenv("TIMEZONE", "Africa/Casablanca"))

# Créneaux horaires de 08:00 à 18:00 (une réservation peut en couvrir plusieurs).
OPEN_TIME = time(8, 0)
CLOSE_TIME = time(18, 0)
SLOT_MINUTES = 60
