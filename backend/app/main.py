from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.pin_recovery import router as pin_recovery_router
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
    description="Milestone 1 deterministic PIN recovery security boundary",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(pin_recovery_router)


@app.get("/health")
def health():
    return {"status": "ok"}
