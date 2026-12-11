from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient
from app.services.auth_service import get_current_user
from app.services.expiry_engine import get_expiry_status
from app.services.grocery_engine import get_estimated_unit_price
from app.services.meal_engine import get_saved_meal_plan

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("", response_class=HTMLResponse)
def view_insights(request: Request, db: Session = Depends(get_db)):
    """Render waste reduction insights backed by current inventory and meal plan."""
    user = get_current_user(request, db)
    uid = user.id if user else None
    slots = get_saved_meal_plan(db, user_id=uid)
    ing_query = db.query(Ingredient)
    ing_query = ing_query.filter(Ingredient.user_id == uid) if uid is not None else ing_query.filter(Ingredient.user_id.is_(None))
    expiring_names = {
        ing.name.strip().lower()
        for ing in ing_query.all()
        if get_expiry_status(ing.expiry_date)["status"] == "expiring_soon"
    }

    used_ingredients: dict[str, dict] = {}
    estimated_savings = 0.0

    for slot in slots:
        for ing in slot["ingredients"]:
            avail = float(ing["available"])
            if avail <= 0:
                continue
            key = ing["name"].strip().lower()
            unit_price = get_estimated_unit_price(ing["name"], ing["unit"])
            estimated_savings += avail * unit_price
            if key not in used_ingredients:
                used_ingredients[key] = {
                    "name": ing["name"],
                    "quantity": 0.0,
                    "unit": ing["unit"],
                    "expiring_soon": key in expiring_names,
                }
            used_ingredients[key]["quantity"] += avail

    used_list = sorted(used_ingredients.values(), key=lambda x: x["name"].lower())
    prioritised_count = sum(1 for item in used_list if item["expiring_soon"])

    return templates.TemplateResponse(
        request=request,
        name="insights.html",
        context={
            "active_page": "insights",
            "current_user": user,
            "has_plan": len(slots) > 0,
            "used_items": used_list,
            "prioritised_count": prioritised_count,
            "estimated_savings": round(estimated_savings, 2),
        },
    )
