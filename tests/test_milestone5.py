from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.ingredient import Ingredient
from app.models.recipe import MealPlanSlot
from app.services.grocery_engine import calculate_grocery_list
from app.services.meal_engine import generate_meal_plan

client = TestClient(app)


def test_grocery_shortfall_aggregation_and_totals():
    db = SessionLocal()
    try:
        db.query(MealPlanSlot).delete()
        db.query(Ingredient).delete()
        # Add plenty of Rice (10 kg) so Rice should NOT appear in shopping list
        db.add(
            Ingredient(
                name="Rice",
                quantity=10,
                unit="kg",
                expiry_date=date.today() + timedelta(days=30),
                category="grain",
            )
        )
        db.commit()

        generate_meal_plan(db)
        grocery = calculate_grocery_list(db)

        assert grocery["has_plan"] is True
        names = [item["name"].lower() for item in grocery["items"]]
        assert "rice" not in names

        # Verify line totals and grand total math
        expected_total = round(sum(item["line_total"] for item in grocery["items"]), 2)
        assert grocery["grand_total"] == expected_total
        for item in grocery["items"]:
            assert item["line_total"] == round(item["quantity"] * item["unit_price"], 2)
    finally:
        db.close()


def test_shopping_route_renders_illustrative_label():
    res = client.get("/shopping")
    assert res.status_code == 200
    assert "Grocery Shopping List" in res.text
    assert "illustrative estimates" in res.text
