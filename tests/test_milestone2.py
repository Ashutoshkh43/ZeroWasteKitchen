from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dashboard_renders_with_summary_and_actions():
    # Guest sees public landing page with Sign In / Create Free Account
    landing = client.get("/")
    assert landing.status_code == 200
    assert "ZeroWaste Kitchen" in landing.text
    assert "Sign In" in landing.text

    # Logged-in user sees Household Dashboard
    reg = client.post("/register", data={"username": "m2_user", "password": "password123"}, follow_redirects=False)
    if reg.status_code != 303:
        client.post("/login", data={"username": "m2_user", "password": "password123"}, follow_redirects=False)
    response = client.get("/")
    assert response.status_code == 200
    assert "Household Dashboard" in response.text
    assert "Total Ingredients" in response.text
    assert "Expiring Soon" in response.text
    assert "Meal Plan Status" in response.text
    assert "Estimated Grocery Spend" in response.text
    assert "Add Ingredient" in response.text
    client.post("/logout", follow_redirects=False)


def test_navigation_links_resolve():
    for path in ["/", "/inventory", "/planner", "/shopping", "/insights"]:
        response = client.get(path)
        assert response.status_code == 200, f"Expected 200 for {path}"
        assert "ZeroWaste Kitchen" in response.text


def test_static_js_served():
    response = client.get("/static/js/app.js")
    assert response.status_code == 200
    assert "nav-toggle" in response.text
