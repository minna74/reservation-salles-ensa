from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from . import models  # noqa: F401  (enregistre les tables)
from .config import CORS_ORIGINS
from .database import Base, SessionLocal, engine
from .routers import admin, availability, reservations, rooms
from .seed import seed_rooms


@asynccontextmanager
async def lifespan(app: FastAPI):
    # SCRUM-34 : la contrainte anti-chevauchement a besoin de l'extension btree_gist.
    if engine.dialect.name == "postgresql":
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    # Une seule source pour le schéma : les modèles. Idempotent sur une base existante.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_rooms(db)
    yield


app = FastAPI(title="RoomBook ENSAO - API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(rooms.router)
app.include_router(availability.router)
app.include_router(reservations.router)
app.include_router(admin.router)


@app.get("/health", tags=["Système"])
def health():
    return {"status": "ok", "service": "roombook-api"}


@app.get("/health/db", tags=["Système"])
def health_db():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"database": "ok"}