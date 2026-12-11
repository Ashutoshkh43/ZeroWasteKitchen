from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient
from app.services.expiry_engine import get_expiry_status

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    """Render the household dashboard overview."""
    ingredients = db.query(Ingredient).order_by(Ingredient.id.desc()).all()
    expiring_items = []
    for ing in ingredients:
        expiry = get_expiry_status(ing.expiry_date)
        if expiry["status"] == "expiring_soon":
            expiring_items.append(
                {
                    "name": ing.name,
                    "expiry_label": f"{expiry['days_remaining']}d left",
                }
            )

    summary = {
        "total_ingredients": len(ingredients),
        "expiring_soon_count": len(expiring_items),
        "meal_plan_status": "Not generated",
        "estimated_spend": "$0.00",
    }
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "active_page": "dashboard",
            "summary": summary,
            "expiring_items": expiring_items[:5],
            "recent_items": ingredients[:5],
        },
    )


@router.get("/planner", response_class=HTMLResponse)
def planner_placeholder(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="placeholder.html",
        context={
            "active_page": "planner",
            "page_title": "Smart Meal Planner",
            "description": "Three-day meal planning will be implemented in Milestone 4.",
        },
    )


@router.get("/shopping", response_class=HTMLResponse)
def shopping_placeholder(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="placeholder.html",
        context={
            "active_page": "shopping",
            "page_title": "Grocery Shopping List",
            "description": "Missing ingredient aggregation and budget estimates will be implemented in Milestone 5.",
        },
    )


@router.get("/insights", response_class=HTMLResponse)
def insights_placeholder(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="placeholder.html",
        context={
            "active_page": "insights",
            "page_title": "Waste Reduction Insights",
            "description": "Waste reduction insights will be added after core features are complete.",
        },
    )
