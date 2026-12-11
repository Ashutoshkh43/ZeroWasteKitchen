from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.ingredient import Ingredient
from app.services.expiry_engine import get_expiry_status

client = TestClient(app)


def test_expiry_status_boundaries():
    today = date(2026, 12, 11)
    assert get_expiry_status(None, today)["status"] == "unknown"
    assert get_expiry_status(today - timedelta(days=1), today)["status"] == "expired"
    assert get_expiry_status(today, today)["status"] == "expiring_soon"
    assert get_expiry_status(today + timedelta(days=2), today)["status"] == "expiring_soon"
    assert get_expiry_status(today + timedelta(days=3), today)["status"] == "fresh"


def test_inventory_crud_and_persistence():
    db = SessionLocal()
    try:
        db.query(Ingredient).filter(Ingredient.name.in_(["Test Tomatoes", "Updated Tomatoes"])).delete(
            synchronize_session=False
        )
        db.commit()
    finally:
        db.close()

    # Create
    res = client.post(
        "/inventory/add",
        data={
            "name": "Test Tomatoes",
            "quantity": "400",
            "unit": "g",
            "category": "vegetable",
            "expiry_date": (date.today() + timedelta(days=1)).isoformat(),
        },
        follow_redirects=False,
    )
    assert res.status_code == 303

    # Read
    list_res = client.get("/inventory")
    assert list_res.status_code == 200
    assert "Test Tomatoes" in list_res.text
    assert "Expiring Soon" in list_res.text

    db = SessionLocal()
    try:
        item = db.query(Ingredient).filter(Ingredient.name == "Test Tomatoes").first()
        assert item is not None
        item_id = item.id
    finally:
        db.close()

    # Update
    edit_res = client.post(
        f"/inventory/{item_id}/edit",
        data={
            "name": "Updated Tomatoes",
            "quantity": "600",
            "unit": "g",
            "category": "vegetable",
            "expiry_date": (date.today() + timedelta(days=5)).isoformat(),
        },
        follow_redirects=False,
    )
    assert edit_res.status_code == 303
    assert "Updated Tomatoes" in client.get("/inventory").text

    # Delete
    del_res = client.post(f"/inventory/{item_id}/delete", follow_redirects=False)
    assert del_res.status_code == 303
    assert "Updated Tomatoes" not in client.get("/inventory").text


def test_inventory_validation_rejects_invalid_inputs():
    bad_qty = client.post(
        "/inventory/add",
        data={"name": "Milk", "quantity": "0", "unit": "litre", "category": "dairy"},
    )
    assert bad_qty.status_code == 400

    bad_name = client.post(
        "/inventory/add",
        data={"name": "   ", "quantity": "2", "unit": "piece", "category": "dairy"},
    )
    assert bad_name.status_code == 400

    bad_date = client.post(
        "/inventory/add",
        data={"name": "Milk", "quantity": "1", "unit": "litre", "expiry_date": "not-a-date"},
    )
    assert bad_date.status_code == 400
