from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db

APP_DIR = Path(__file__).resolve().parent

app = FastAPI(title="ZeroWaste Kitchen")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
templates = Jinja2Templates(directory=APP_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    """Render the Milestone 1 landing page and verify DB session."""
    db.execute(text("SELECT 1"))
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "title": "ZeroWaste Kitchen",
            "tagline": "Plan smarter. Waste less.",
            "db_status": "Connected",
        },
    )
