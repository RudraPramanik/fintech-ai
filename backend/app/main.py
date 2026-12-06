from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.pin_recovery import router as pin_recovery_router
from app.config import get_settings
from app.db import SessionLocal, init_db
from app.services.mock_banking import seed_customers


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_customers(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="PIN Reset Harness Backend",
    description=(
        "Deterministic PIN recovery security boundary with LangGraph "
        "conversational harness and browser CORS for the Milestone 3 frontend"
    ),
    version="0.3.0",
    lifespan=lifespan,
)

_settings = get_settings()
_origins = [
    origin.strip()
    for origin in (_settings.cors_origins or "").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pin_recovery_router)


@app.get("/health")
def health():
    return {"status": "ok"}
