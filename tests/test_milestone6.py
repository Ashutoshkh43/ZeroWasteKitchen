from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.ingredient import Ingredient
from app.models.recipe import MealPlanSlot

client = TestClient(app)


def test_end_to_end_inventory_to_planner_to_shopping_flow():
    db = SessionLocal()
    try:
        db.query(MealPlanSlot).delete()
        db.query(Ingredient).delete()
        db.commit()
    finally:
        db.close()

    # Register & login user for end-to-end flow
    reg = client.post("/register", data={"username": "m6_e2e_user", "password": "password123"}, follow_redirects=False)
    if reg.status_code != 303:
        client.post("/login", data={"username": "m6_e2e_user", "password": "password123"}, follow_redirects=False)

    soon = (date.today() + timedelta(days=1)).isoformat()

    # 1. Add near-expiry Tomatoes (1 kg) and Eggs (12 pieces) via form route
    r1 = client.post(
        "/inventory/add",
        data={
            "name": "Tomatoes",
            "quantity": "1",
            "unit": "kg",
            "category": "vegetable",
            "expiry_date": soon,
        },
        follow_redirects=False,
    )
    assert r1.status_code == 303

    r2 = client.post(
        "/inventory/add",
        data={
            "name": "Eggs",
            "quantity": "12",
            "unit": "piece",
            "category": "protein",
            "expiry_date": soon,
        },
        follow_redirects=False,
    )
    assert r2.status_code == 303

    # 2. Generate 3-day meal plan
    gen = client.post("/planner/generate", follow_redirects=False)
    assert gen.status_code == 303

    planner_page = client.get("/planner")
    assert planner_page.status_code == 200
    assert "Day 1" in planner_page.text
    assert "Day 2" in planner_page.text
    assert "Day 3" in planner_page.text

    # 3. Check shopping list
    shopping_page = client.get("/shopping")
    assert shopping_page.status_code == 200
    assert "Estimated Total Spend" in shopping_page.text

    # 4. Dashboard reflects live inventory, meal plan status, and estimated spend
    dash = client.get("/")
    assert dash.status_code == 200
    assert "meals planned" in dash.text
    assert "Tomatoes" in dash.text
