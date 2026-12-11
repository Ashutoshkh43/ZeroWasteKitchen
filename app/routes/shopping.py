from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.grocery_engine import calculate_grocery_list

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter(prefix="/shopping", tags=["shopping"])


@router.get("", response_class=HTMLResponse)
def view_shopping_list(request: Request, db: Session = Depends(get_db)):
    """Render the aggregated grocery shopping list and estimated spend."""
    grocery = calculate_grocery_list(db)
    return templates.TemplateResponse(
        request=request,
        name="shopping.html",
        context={
            "active_page": "shopping",
            "has_plan": grocery["has_plan"],
            "items": grocery["items"],
            "grand_total": grocery["grand_total"],
        },
    )
