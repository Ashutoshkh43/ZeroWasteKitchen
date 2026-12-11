from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """Render the household dashboard overview."""
    summary = {
        "total_ingredients": 0,
        "expiring_soon_count": 0,
        "meal_plan_status": "Not generated",
        "estimated_spend": "$0.00",
    }
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "active_page": "dashboard",
            "summary": summary,
            "expiring_items": [],
            "recent_items": [],
        },
    )


@router.get("/inventory", response_class=HTMLResponse)
def inventory_placeholder(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="placeholder.html",
        context={
            "active_page": "inventory",
            "page_title": "Kitchen Inventory",
            "description": "Ingredient management will be implemented in Milestone 3.",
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
