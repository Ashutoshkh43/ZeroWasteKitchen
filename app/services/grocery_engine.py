from sqlalchemy.orm import Session

from app.services.meal_engine import get_saved_meal_plan

# Illustrative sample unit prices (not live market prices)
ILLUSTRATIVE_UNIT_PRICES: dict[tuple[str, str], float] = {
    ("eggs", "piece"): 0.35,
    ("tomatoes", "g"): 0.004,
    ("spinach", "g"): 0.012,
    ("oats", "g"): 0.003,
    ("bananas", "piece"): 0.30,
    ("milk", "ml"): 0.0015,
    ("yogurt", "g"): 0.005,
    ("chickpeas", "g"): 0.004,
    ("cucumber", "piece"): 0.80,
    ("tortillas", "piece"): 0.40,
    ("cheese", "g"): 0.015,
    ("lentils", "g"): 0.004,
    ("carrots", "g"): 0.003,
    ("onions", "piece"): 0.50,
    ("pasta", "g"): 0.003,
    ("chicken", "g"): 0.012,
    ("rice", "g"): 0.003,
}

DEFAULT_UNIT_PRICE = {
    "g": 0.005,
    "ml": 0.002,
    "piece": 0.50,
    "cup": 0.60,
    "tbsp": 0.15,
}


def get_estimated_unit_price(name: str, unit: str) -> float:
    """Return an illustrative unit price for a given ingredient and normalized unit."""
    key = (name.strip().lower(), unit.strip().lower())
    if key in ILLUSTRATIVE_UNIT_PRICES:
        return ILLUSTRATIVE_UNIT_PRICES[key]
    return DEFAULT_UNIT_PRICE.get(unit.strip().lower(), 0.50)


def calculate_grocery_list(db: Session) -> dict:
    """Aggregate missing ingredient quantities from the saved meal plan and estimate spend."""
    slots = get_saved_meal_plan(db)
    if not slots:
        return {"has_plan": False, "items": [], "grand_total": 0.0}

    aggregated: dict[tuple[str, str], dict] = {}
    for slot in slots:
        for ing in slot["ingredients"]:
            missing = float(ing["missing"])
            if missing <= 0:
                continue
            key = (ing["name"].strip().lower(), ing["unit"].strip().lower())
            if key not in aggregated:
                aggregated[key] = {
                    "name": ing["name"],
                    "quantity": 0.0,
                    "unit": ing["unit"],
                }
            aggregated[key]["quantity"] += missing

    items = []
    grand_total = 0.0
    for entry in sorted(aggregated.values(), key=lambda x: x["name"].lower()):
        qty = round(entry["quantity"], 2)
        unit_price = get_estimated_unit_price(entry["name"], entry["unit"])
        line_total = round(qty * unit_price, 2)
        grand_total += line_total
        items.append(
            {
                "name": entry["name"],
                "quantity": qty,
                "unit": entry["unit"],
                "unit_price": unit_price,
                "line_total": line_total,
            }
        )

    return {
        "has_plan": True,
        "items": items,
        "grand_total": round(grand_total, 2),
    }
