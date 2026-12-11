from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)


def test_user_registration_login_and_sample_data():
    db = SessionLocal()
    try:
        db.query(User).filter(User.username == "test_sharma").delete()
        db.commit()
    finally:
        db.close()

    reg = client.post(
        "/register",
        data={"username": "test_sharma", "password": "password123"},
        follow_redirects=False,
    )
    assert reg.status_code == 303

    inv = client.get("/inventory")
    assert inv.status_code == 200
    assert "Tomatoes" in inv.text  # Seeded dummy data for new user
    assert "Logout (test_sharma)" in inv.text

    out = client.post("/logout", follow_redirects=False)
    assert out.status_code == 303


def test_nutrition_content_displayed_on_planner():
    from app.services.meal_engine import seed_sample_inventory
    with SessionLocal() as db:
        seed_sample_inventory(db, user_id=None)
    client.post("/planner/generate", follow_redirects=False)
    planner = client.get("/planner")
    assert planner.status_code == 200
    assert "kcal" in planner.text
    assert "Nutrition/serving:" in planner.text


def test_ai_chatbot_endpoint():
    res = client.post("/api/ai-chat", json={"message": "What can I cook with Tomatoes?"})
    assert res.status_code == 200
    data = res.json()
    assert data["source"] in {"tokenrouter", "groq", "gemini", "fallback"}
    assert len(data["reply"]) > 5
