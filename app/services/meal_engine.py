from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from app.models.ingredient import Ingredient
from app.models.recipe import MealPlanSlot, Recipe, RecipeIngredient
from app.services.expiry_engine import get_expiry_status

HOUSEHOLD_SERVINGS = 4
MEAL_TYPES = ["breakfast", "lunch", "dinner"]

CURATED_RECIPES = [
    {
        "name": "Kanda Poha",
        "meal_type": "breakfast",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Rinse flattened rice (poha), sauté onions, mustard seeds, curry leaves, turmeric, and toss gently.",
        "ingredients": [
            ("Poha", 160, "g"),
            ("Onions", 1, "piece"),
            ("Potatoes", 100, "g"),
            ("Peanuts", 30, "g"),
        ],
    },
    {
        "name": "Masala Omelette",
        "meal_type": "breakfast",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Whisk eggs with chopped onions, tomatoes, green chilli, and coriander; cook on tawa.",
        "ingredients": [
            ("Eggs", 4, "piece"),
            ("Tomatoes", 100, "g"),
            ("Onions", 1, "piece"),
            ("Spinach", 50, "g"),
        ],
    },
    {
        "name": "Aloo Paratha",
        "meal_type": "breakfast",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Stuff whole-wheat dough with spiced mashed potatoes and roast with ghee or oil.",
        "ingredients": [
            ("Wheat Flour", 200, "g"),
            ("Potatoes", 200, "g"),
            ("Onions", 1, "piece"),
            ("Curd", 100, "g"),
        ],
    },
    {
        "name": "Dal Tadka & Jeera Rice",
        "meal_type": "lunch",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Pressure-cook toor dal, temper with cumin, garlic, and tomatoes; serve with jeera rice.",
        "ingredients": [
            ("Toor Dal", 150, "g"),
            ("Rice", 180, "g"),
            ("Tomatoes", 150, "g"),
            ("Onions", 1, "piece"),
        ],
    },
    {
        "name": "Rajma Chawal",
        "meal_type": "lunch",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Simmer kidney beans in spiced onion-tomato gravy and serve over steamed rice.",
        "ingredients": [
            ("Rajma", 160, "g"),
            ("Rice", 180, "g"),
            ("Tomatoes", 150, "g"),
            ("Onions", 1, "piece"),
        ],
    },
    {
        "name": "Chana Masala & Roti",
        "meal_type": "lunch",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Cook chickpeas in tangy tomato-onion masala and serve with hot whole-wheat rotis.",
        "ingredients": [
            ("Chickpeas", 200, "g"),
            ("Wheat Flour", 180, "g"),
            ("Tomatoes", 150, "g"),
            ("Onions", 1, "piece"),
        ],
    },
    {
        "name": "Paneer Bhurji & Roti",
        "meal_type": "dinner",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Scramble fresh paneer with onions, tomatoes, turmeric, and garam masala; serve with roti.",
        "ingredients": [
            ("Paneer", 200, "g"),
            ("Wheat Flour", 180, "g"),
            ("Tomatoes", 120, "g"),
            ("Onions", 1, "piece"),
        ],
    },
    {
        "name": "Veg Pulao",
        "meal_type": "dinner",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "Cook basmati rice with mixed carrots, peas, potatoes, onions, and whole spices.",
        "ingredients": [
            ("Rice", 200, "g"),
            ("Carrots", 120, "g"),
            ("Potatoes", 120, "g"),
            ("Onions", 1, "piece"),
        ],
    },
    {
        "name": "Moong Dal Khichdi",
        "meal_type": "dinner",
        "servings": 2,
        "image_url": "/static/images/indian-dish.svg",
        "instructions": "One-pot comfort meal of rice, moong dal, carrots, and spinach tempered with cumin.",
        "ingredients": [
            ("Rice", 150, "g"),
            ("Moong Dal", 120, "g"),
            ("Carrots", 100, "g"),
            ("Spinach", 60, "g"),
        ],
    },
]


def normalize_quantity(quantity: float, unit: str) -> tuple[float, str]:
    """Convert kg->g and litre->ml for consistent stock comparison."""
    u = unit.strip().lower()
    if u == "kg":
        return quantity * 1000.0, "g"
    if u in {"litre", "liter", "l"}:
        return quantity * 1000.0, "ml"
    return float(quantity), u


def seed_recipes(db: Session) -> None:
    """Populate the curated Indian recipe dataset if empty or outdated."""
    if db.query(Recipe).filter(Recipe.name == "Kanda Poha").count() > 0:
        return

    db.query(MealPlanSlot).delete()
    db.query(RecipeIngredient).delete()
    db.query(Recipe).delete()
    db.flush()

    for entry in CURATED_RECIPES:
        recipe = Recipe(
            name=entry["name"],
            meal_type=entry["meal_type"],
            servings=entry["servings"],
            image_url=entry.get("image_url", "/static/images/indian-dish.svg"),
            instructions=entry["instructions"],
        )
        db.add(recipe)
        db.flush()
        for ing_name, qty, unit in entry["ingredients"]:
            db.add(
                RecipeIngredient(
                    recipe_id=recipe.id,
                    ingredient_name=ing_name,
                    quantity=qty,
                    unit=unit,
                )
            )
    db.commit()


def scale_quantity(base_qty: float, base_servings: int, target_servings: int = HOUSEHOLD_SERVINGS) -> float:
    """Scale a recipe ingredient quantity from base servings to target servings."""
    if base_servings <= 0:
        return float(base_qty)
    return round(float(base_qty) * (target_servings / base_servings), 2)


def _build_usable_stock(db: Session, today: Optional[date] = None) -> dict[tuple[str, str], dict]:
    """Build a temporary stock map of non-expired ingredients, keyed by (lowercase_name, normalized_unit)."""
    stock: dict[tuple[str, str], dict] = {}
    for ing in db.query(Ingredient).all():
        expiry = get_expiry_status(ing.expiry_date, today=today)
        if expiry["status"] == "expired":
            continue
        norm_qty, norm_unit = normalize_quantity(ing.quantity, ing.unit)
        key = (ing.name.strip().lower(), norm_unit)
        if key not in stock:
            stock[key] = {"qty": 0.0, "expiring_soon": False, "display_name": ing.name.strip()}
        stock[key]["qty"] += norm_qty
        if expiry["status"] == "expiring_soon":
            stock[key]["expiring_soon"] = True
    return stock


def generate_meal_plan(
    db: Session,
    days: int = 3,
    target_servings: int = HOUSEHOLD_SERVINGS,
    today: Optional[date] = None,
) -> list[dict]:
    """Generate and persist a 3-day meal plan (breakfast, lunch, dinner) without double-counting stock."""
    seed_recipes(db)
    stock = _build_usable_stock(db, today=today)
    used_recipe_ids: set[int] = set()

    db.query(MealPlanSlot).delete()
    db.flush()

    plan_slots: list[dict] = []

    for day in range(1, days + 1):
        for meal_type in MEAL_TYPES:
            candidates = db.query(Recipe).filter(Recipe.meal_type == meal_type).all()
            if not candidates:
                continue

            best_recipe = None
            best_score = -10_000.0
            best_reason = "Balanced household option"

            for recipe in candidates:
                score = 0.0
                expiring_used: list[str] = []
                matched_used: list[str] = []

                for req in recipe.ingredients:
                    needed_qty = scale_quantity(req.quantity, recipe.servings, target_servings)
                    norm_needed, norm_unit = normalize_quantity(needed_qty, req.unit)
                    key = (req.ingredient_name.strip().lower(), norm_unit)
                    avail = stock.get(key, {}).get("qty", 0.0)
                    if avail > 0:
                        used_ratio = min(avail, norm_needed) / norm_needed if norm_needed > 0 else 0.0
                        if stock[key]["expiring_soon"]:
                            score += 50.0 * used_ratio
                            expiring_used.append(req.ingredient_name)
                        else:
                            score += 20.0 * used_ratio
                            matched_used.append(req.ingredient_name)

                if recipe.id in used_recipe_ids:
                    score -= 15.0

                if score > best_score:
                    best_score = score
                    best_recipe = recipe
                    if expiring_used:
                        best_reason = f"Uses {', '.join(expiring_used[:2])} expiring soon"
                    elif matched_used:
                        best_reason = f"Uses available {', '.join(matched_used[:2])}"
                    else:
                        best_reason = "Balanced household option"

            if best_recipe is None:
                continue

            used_recipe_ids.add(best_recipe.id)
            ingredient_details = []
            for req in best_recipe.ingredients:
                needed_qty = scale_quantity(req.quantity, best_recipe.servings, target_servings)
                norm_needed, norm_unit = normalize_quantity(needed_qty, req.unit)
                key = (req.ingredient_name.strip().lower(), norm_unit)
                avail = stock.get(key, {}).get("qty", 0.0)
                allocated = min(avail, norm_needed)
                if key in stock:
                    stock[key]["qty"] = max(0.0, avail - allocated)
                missing = round(max(0.0, norm_needed - allocated), 2)
                ingredient_details.append(
                    {
                        "name": req.ingredient_name,
                        "required": round(norm_needed, 2),
                        "unit": norm_unit,
                        "available": round(allocated, 2),
                        "missing": missing,
                    }
                )

            slot = MealPlanSlot(
                day=day,
                meal_type=meal_type,
                recipe_id=best_recipe.id,
                reason=best_reason,
            )
            db.add(slot)
            plan_slots.append(
                {
                    "day": day,
                    "meal_type": meal_type,
                    "recipe": best_recipe,
                    "reason": best_reason,
                    "ingredients": ingredient_details,
                }
            )

    db.commit()
    return plan_slots


def get_saved_meal_plan(
    db: Session,
    target_servings: int = HOUSEHOLD_SERVINGS,
    today: Optional[date] = None,
) -> list[dict]:
    """Load the saved 3-day meal plan and compute per-slot availability without double-counting."""
    slots = (
        db.query(MealPlanSlot)
        .order_by(MealPlanSlot.day.asc(), MealPlanSlot.id.asc())
        .all()
    )
    if not slots:
        return []

    stock = _build_usable_stock(db, today=today)
    result = []
    for slot in slots:
        recipe = slot.recipe
        ingredient_details = []
        for req in recipe.ingredients:
            needed_qty = scale_quantity(req.quantity, recipe.servings, target_servings)
            norm_needed, norm_unit = normalize_quantity(needed_qty, req.unit)
            key = (req.ingredient_name.strip().lower(), norm_unit)
            avail = stock.get(key, {}).get("qty", 0.0)
            allocated = min(avail, norm_needed)
            if key in stock:
                stock[key]["qty"] = max(0.0, avail - allocated)
            missing = round(max(0.0, norm_needed - allocated), 2)
            ingredient_details.append(
                {
                    "name": req.ingredient_name,
                    "required": round(norm_needed, 2),
                    "unit": norm_unit,
                    "available": round(allocated, 2),
                    "missing": missing,
                }
            )
        result.append(
            {
                "day": slot.day,
                "meal_type": slot.meal_type,
                "recipe": recipe,
                "reason": slot.reason,
                "ingredients": ingredient_details,
            }
        )
    return result
