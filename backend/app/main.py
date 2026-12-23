from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import CORS_ORIGINS
from .routers import rooms, availability, reservations


app = FastAPI(title="RoomBook ENSAO API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rooms.router)
app.include_router(availability.router)
app.include_router(reservations.router)

@app.get("/health", tags=["Système"])
def health():
    return {"status": "ok", "service": "roombook-api"}