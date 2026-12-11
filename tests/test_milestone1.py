from fastapi.testclient import TestClient

from app.database import check_db_connection
from app.main import app

client = TestClient(app)


def test_homepage_renders():
    response = client.get("/")
    assert response.status_code == 200
    assert "ZeroWaste Kitchen" in response.text
    assert "Plan smarter. Waste less." in response.text
    assert "Connected" in response.text


def test_static_css_served():
    response = client.get("/static/css/style.css")
    assert response.status_code == 200
    assert "--accent" in response.text


def test_database_connectivity():
    assert check_db_connection() is True
