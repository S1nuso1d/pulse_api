from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.db import Base, SessionLocal, engine
from app import models  # noqa: F401 — импорт регистрирует модели в metadata
from app.services import seed_plans


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_plans(db)
    yield


app = FastAPI(
    title=settings.app_name,
    description="Backend для регистрации клиентов, продажи абонементов и учёта посещений.",
    version=settings.app_version,
    lifespan=lifespan,
)
app.include_router(api_router)


@app.get("/", tags=["Служебное"], include_in_schema=False)
def root():
    return {"message": "Pulsea Membership API", "docs": "/docs"}
