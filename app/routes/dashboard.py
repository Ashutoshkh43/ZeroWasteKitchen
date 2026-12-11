from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient
from app.models.recipe import MealPlanSlot
from app.services.ai_engine import chat_with_ai, get_realtime_indian_suggestions
from app.services.auth_service import get_current_user
from app.services.expiry_engine import get_expiry_status
from app.services.grocery_engine import calculate_grocery_list

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    """Render the public landing page for guests, or the household dashboard for logged-in users."""
    user = get_current_user(request, db)
    if user is None:
        return templates.TemplateResponse(
            request=request,
            name="landing.html",
            context={"active_page": "dashboard", "current_user": None},
        )
    uid = user.id

    ing_query = db.query(Ingredient)
    ing_query = ing_query.filter(Ingredient.user_id == uid) if uid is not None else ing_query.filter(Ingredient.user_id.is_(None))
    ingredients = ing_query.order_by(Ingredient.id.desc()).all()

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

    plan_query = db.query(MealPlanSlot)
    plan_query = plan_query.filter(MealPlanSlot.user_id == uid) if uid is not None else plan_query.filter(MealPlanSlot.user_id.is_(None))
    plan_count = plan_query.count()
    meal_plan_status = f"{plan_count}/9 meals planned" if plan_count > 0 else "Not generated"
    grocery = calculate_grocery_list(db, user_id=uid)

    summary = {
        "total_ingredients": len(ingredients),
        "expiring_soon_count": len(expiring_items),
        "meal_plan_status": meal_plan_status,
        "estimated_spend": f"₹{grocery['grand_total']:.2f}",
    }
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "active_page": "dashboard",
            "current_user": user,
            "summary": summary,
            "expiring_items": expiring_items[:5],
            "recent_items": ingredients[:5],
        },
    )



@router.post("/api/ai-suggestions", response_class=JSONResponse)
def ai_suggestions(db: Session = Depends(get_db)):
    """Return real-time Indian zero-waste meal suggestions via Groq AI or fallback."""
    return get_realtime_indian_suggestions(db)


class ChatRequest(BaseModel):
    message: str


@router.post("/api/ai-chat", response_class=JSONResponse)
def ai_chat(payload: ChatRequest, request: Request, db: Session = Depends(get_db)):
    """Interactive chatbot endpoint for Indian zero-waste cooking & nutrition."""
    user = get_current_user(request, db)
    uid = user.id if user else None
    return chat_with_ai(db, payload.message, user_id=uid)
