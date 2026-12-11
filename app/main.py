from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import Base, SessionLocal, engine, ensure_schema_columns
from app.models import ingredient, recipe, user  # noqa: F401
from app.routes.auth import router as auth_router
from app.routes.dashboard import router as dashboard_router
from app.routes.insights import router as insights_router
from app.routes.inventory import router as inventory_router
from app.routes.planner import router as planner_router
from app.routes.shopping import router as shopping_router
from app.services.auth_service import seed_demo_users
from app.services.meal_engine import seed_recipes, seed_sample_inventory

APP_DIR = Path(__file__).resolve().parent

Base.metadata.create_all(bind=engine)
ensure_schema_columns()
with SessionLocal() as db:
    seed_recipes(db)
    seed_sample_inventory(db, user_id=None)
    seed_demo_users(db)

app = FastAPI(title="ZeroWaste Kitchen")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(inventory_router)
app.include_router(planner_router)
app.include_router(shopping_router)
app.include_router(insights_router)
