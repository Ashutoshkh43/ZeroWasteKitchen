from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.services.meal_engine import seed_sample_inventory

client = TestClient(app)


def test_indian_dish_image_served():
    res = client.get("/static/images/indian-dish.svg")
    assert res.status_code == 200
    assert "INDIAN HOME KITCHEN" in res.text


def test_indian_recipes_and_inr_currency():
    with SessionLocal() as db:
        seed_sample_inventory(db, user_id=None)
    client.post("/planner/generate", follow_redirects=False)
    planner = client.get("/planner")
    assert planner.status_code == 200
    assert ".jpg" in planner.text

    shopping = client.get("/shopping")
    assert shopping.status_code == 200
    assert "₹" in shopping.text


def test_ai_suggestions_endpoint_returns_response():
    res = client.post("/api/ai-suggestions")
    assert res.status_code == 200
    data = res.json()
    assert data["source"] in {"tokenrouter", "groq", "gemini", "fallback"}
    assert len(data["suggestion"]) > 0
