from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ingredient import Ingredient
from app.services.auth_service import get_current_user
from app.services.expiry_engine import get_expiry_status

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter(prefix="/inventory", tags=["inventory"])

ALLOWED_UNITS = ["g", "kg", "ml", "litre", "piece", "cup", "tbsp"]
ALLOWED_CATEGORIES = ["vegetable", "fruit", "dairy", "grain", "protein", "pantry", "other"]


def _parse_expiry_date(raw_date: Optional[str]) -> Optional[date]:
    if not raw_date or not raw_date.strip():
        return None
    try:
        return date.fromisoformat(raw_date.strip())
    except ValueError as exc:
        raise ValueError("Invalid expiry date format. Use YYYY-MM-DD.") from exc


def _validate_ingredient_fields(
    name: str,
    quantity: float,
    unit: str,
    category: str,
) -> tuple[str, float, str, str]:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Ingredient name is required.")
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    clean_unit = unit.strip().lower()
    if not clean_unit:
        raise ValueError("Unit is required.")
    clean_category = category.strip().lower() or "pantry"
    return clean_name, float(quantity), clean_unit, clean_category


@router.get("", response_class=HTMLResponse)
def list_inventory(
    request: Request,
    q: str = "",
    status: str = "",
    error: str = "",
    db: Session = Depends(get_db),
):
    """Render the kitchen inventory page with optional search and status filter."""
    user = get_current_user(request, db)
    uid = user.id if user else None
    query = db.query(Ingredient)
    query = query.filter(Ingredient.user_id == uid) if uid is not None else query.filter(Ingredient.user_id.is_(None))
    query = query.order_by(Ingredient.id.desc())
    if q.strip():
        query = query.filter(Ingredient.name.ilike(f"%{q.strip()}%"))

    items = []
    for ing in query.all():
        expiry = get_expiry_status(ing.expiry_date)
        if status and expiry["status"] != status:
            continue
        items.append(
            {
                "id": ing.id,
                "name": ing.name,
                "quantity": ing.quantity,
                "unit": ing.unit,
                "expiry_date": ing.expiry_date.isoformat() if ing.expiry_date else "",
                "category": ing.category,
                "expiry": expiry,
            }
        )

    return templates.TemplateResponse(
        request=request,
        name="inventory.html",
        context={
            "active_page": "inventory",
            "current_user": user,
            "items": items,
            "q": q,
            "status_filter": status,
            "error": error,
            "units": ALLOWED_UNITS,
            "categories": ALLOWED_CATEGORIES,
        },
    )


@router.post("/add")
def add_ingredient(
    request: Request,
    name: str = Form(...),
    quantity: float = Form(...),
    unit: str = Form(...),
    expiry_date: Optional[str] = Form(None),
    category: str = Form("pantry"),
    db: Session = Depends(get_db),
):
    """Validate and persist a new ingredient."""
    try:
        clean_name, clean_qty, clean_unit, clean_cat = _validate_ingredient_fields(
            name, quantity, unit, category
        )
        parsed_date = _parse_expiry_date(expiry_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    user = get_current_user(request, db)
    ingredient = Ingredient(
        name=clean_name,
        quantity=clean_qty,
        unit=clean_unit,
        expiry_date=parsed_date,
        category=clean_cat,
        user_id=user.id if user else None,
    )
    db.add(ingredient)
    db.commit()
    return RedirectResponse(url="/inventory", status_code=303)


@router.post("/{item_id}/edit")
def edit_ingredient(
    item_id: int,
    name: str = Form(...),
    quantity: float = Form(...),
    unit: str = Form(...),
    expiry_date: Optional[str] = Form(None),
    category: str = Form("pantry"),
    db: Session = Depends(get_db),
):
    """Update an existing ingredient."""
    ingredient = db.query(Ingredient).filter(Ingredient.id == item_id).first()
    if not ingredient:
        raise HTTPException(status_code=404, detail="Ingredient not found.")

    try:
        clean_name, clean_qty, clean_unit, clean_cat = _validate_ingredient_fields(
            name, quantity, unit, category
        )
        parsed_date = _parse_expiry_date(expiry_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ingredient.name = clean_name
    ingredient.quantity = clean_qty
    ingredient.unit = clean_unit
    ingredient.expiry_date = parsed_date
    ingredient.category = clean_cat
    db.commit()
    return RedirectResponse(url="/inventory", status_code=303)


@router.post("/{item_id}/delete")
def delete_ingredient(item_id: int, db: Session = Depends(get_db)):
    """Delete an ingredient from inventory."""
    ingredient = db.query(Ingredient).filter(Ingredient.id == item_id).first()
    if not ingredient:
        raise HTTPException(status_code=404, detail="Ingredient not found.")
    db.delete(ingredient)
    db.commit()
    return RedirectResponse(url="/inventory", status_code=303)
