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
- **Waste Reduction Insights (`/insights`)**: Shows inventory ingredients utilised in the current plan, near-expiry items prioritised, and illustrative spend avoided.

## Demo Scenario
1. Open `/inventory` and add:
   - `Tomatoes`, `500 g`, category `vegetable`, expiry date = tomorrow (`Expiring Soon`)
   - `Spinach`, `200 g`, category `vegetable`, expiry date = tomorrow (`Expiring Soon`)
   - `Eggs`, `12 piece`, category `protein`, expiry date = 5 days from today (`Fresh`)
2. Open `/planner` and click **Generate 3-Day Plan** to create 9 meals for 4 people.
3. Open `/shopping` to view aggregated missing ingredients and illustrative total spend.
4. Open `/insights` and `/` (Dashboard) to review summary metrics and waste reduction impact.

## Indian Localization & Groq AI
- **Indian Recipes & Dish Images**: Includes Kanda Poha, Masala Omelette, Aloo Paratha, Dal Tadka & Jeera Rice, Rajma Chawal, Chana Masala & Roti, Paneer Bhurji & Roti, Veg Pulao, and Moong Dal Khichdi with dish imagery.
- **INR (₹) Estimates**: Illustrative unit prices and totals are displayed in `₹`.
- **Groq Real-Time AI**: Set `GROQ_API_KEY=your_key` in `.env` (excluded from Git) to enable real-time Indian zero-waste suggestions on the Dashboard; falls back to deterministic tips when unset.
