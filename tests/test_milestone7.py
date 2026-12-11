from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_insights_page_renders():
    res = client.get("/insights")
    assert res.status_code == 200
    assert "Waste Reduction Insights" in res.text
