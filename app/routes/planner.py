from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.meal_engine import (
    HOUSEHOLD_SERVINGS,
    generate_meal_plan,
    get_saved_meal_plan,
)

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter(prefix="/planner", tags=["planner"])


@router.get("", response_class=HTMLResponse)
def view_planner(request: Request, db: Session = Depends(get_db)):
    """Render the 3-day meal planner page."""
    slots = get_saved_meal_plan(db)
    days = {1: [], 2: [], 3: []}
    for slot in slots:
        days.setdefault(slot["day"], []).append(slot)

    return templates.TemplateResponse(
        request=request,
        name="planner.html",
        context={
            "active_page": "planner",
            "days": days,
            "has_plan": len(slots) > 0,
            "total_slots": len(slots),
            "household_servings": HOUSEHOLD_SERVINGS,
        },
    )


@router.post("/generate")
def generate_plan(db: Session = Depends(get_db)):
    """Generate a fresh 3-day meal plan for four people."""
    generate_meal_plan(db)
    return RedirectResponse(url="/planner", status_code=303)
