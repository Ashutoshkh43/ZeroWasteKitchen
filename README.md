# ZeroWaste Kitchen

**Plan smarter. Waste less.**

A FastAPI + Jinja2 + SQLite web application for a household of four to track kitchen ingredients, prioritise items nearing expiry, plan three days of meals (breakfast, lunch, dinner), and estimate additional grocery spending.

## Setup & Run

```powershell
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

## Run Tests

```powershell
pytest
```

## Features Implemented
- **Dashboard (`/`)**: Household summary cards, expiring-soon list, recently added ingredients, and quick actions.
- **Kitchen Inventory (`/inventory`)**: Add, edit, delete, search, and filter ingredients with SQLite persistence and automatic expiry status (`Fresh`, `Expiring Soon`, `Expired`, `No Expiry`).
- **Smart Meal Planner (`/planner`)**: Deterministic 3-day meal plan (9 slots: breakfast, lunch, dinner) scaled for 4 people, prioritising near-expiry usable ingredients, excluding expired items, and preventing stock double-counting.
- **Grocery Shopping List (`/shopping`)**: Aggregates missing ingredient quantities across the 3-day plan, excludes ingredients already in sufficient stock, and calculates line totals and grand total using illustrative unit prices.
