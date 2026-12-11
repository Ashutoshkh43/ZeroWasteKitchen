from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.ingredient import Ingredient
from app.models.recipe import MealPlanSlot
from app.services.meal_engine import generate_meal_plan, scale_quantity

client = TestClient(app)


def _clear_inventory_and_plan():
    db = SessionLocal()
    try:
        db.query(MealPlanSlot).delete()
        db.query(Ingredient).delete()
        db.commit()
    finally:
        db.close()


def test_serving_scale_to_four():
    assert scale_quantity(150, 2, 4) == 300.0
    assert scale_quantity(1, 2, 4) == 2.0


def test_generate_nine_meal_slots_and_exclude_expired():
    _clear_inventory_and_plan()
    today = date.today()
    db = SessionLocal()
    try:
        # Expired tomatoes should be ignored; fresh spinach should be used
        db.add(
            Ingredient(
                name="Tomatoes",
                quantity=500,
                unit="g",
                expiry_date=today - timedelta(days=1),
                category="vegetable",
            )
        )
        db.add(
            Ingredient(
                name="Spinach",
                quantity=200,
                unit="g",
                expiry_date=today + timedelta(days=1),
                category="vegetable",
            )
        )
        db.commit()

        slots = generate_meal_plan(db, today=today)
        assert 1 <= len(slots) <= 9

        # Verify Tomatoes available is 0 across all slots because it was expired
        for slot in slots:
            for ing in slot["ingredients"]:
                if ing["name"].lower() == "tomatoes":
                    assert ing["available"] == 0.0

        # Verify Spinach (200g total) is not double-counted across meals
        total_spinach_allocated = sum(
            ing["available"]
            for slot in slots
            for ing in slot["ingredients"]
            if ing["name"].lower() == "spinach"
        )
        assert total_spinach_allocated <= 200.0
    finally:
        db.close()


def test_planner_routes():
    res = client.post("/planner/generate", follow_redirects=False)
    assert res.status_code == 303

    page = client.get("/planner")
    assert page.status_code == 200
    assert "Day 1" in page.text
    assert "Day 2" in page.text
    assert "Day 3" in page.text
    assert "4 servings" in page.text
