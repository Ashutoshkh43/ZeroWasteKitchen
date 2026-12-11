from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routes.dashboard import router as dashboard_router

APP_DIR = Path(__file__).resolve().parent

app = FastAPI(title="ZeroWaste Kitchen")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.include_router(dashboard_router)
