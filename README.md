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
