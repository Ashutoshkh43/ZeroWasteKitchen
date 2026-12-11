from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.models import ingredient  # noqa: F401
from app.routes.dashboard import router as dashboard_router
from app.routes.inventory import router as inventory_router

APP_DIR = Path(__file__).resolve().parent

Base.metadata.create_all(bind=engine)

app = FastAPI(title="ZeroWaste Kitchen")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.include_router(dashboard_router)
app.include_router(inventory_router)
