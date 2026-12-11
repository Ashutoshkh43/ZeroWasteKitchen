from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.services.auth_service import (
    SESSION_COOKIE_NAME,
    hash_password,
    verify_password,
)
from app.services.meal_engine import seed_sample_inventory

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter(tags=["auth"])


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="auth.html",
        context={"active_page": "auth", "mode": "login", "error": ""},
    )


@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == username.strip().lower()).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="auth.html",
            context={"active_page": "auth", "mode": "login", "error": "Invalid username or password."},
            status_code=400,
        )
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(SESSION_COOKIE_NAME, str(user.id), httponly=True, samesite="lax")
    return response


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="auth.html",
        context={"active_page": "auth", "mode": "register", "error": ""},
    )


@router.post("/register")
def register_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    clean_user = username.strip().lower()
    if len(clean_user) < 3 or len(password) < 4:
        return templates.TemplateResponse(
            request=request,
            name="auth.html",
            context={
                "active_page": "auth",
                "mode": "register",
                "error": "Username must be at least 3 chars and password at least 4 chars.",
            },
            status_code=400,
        )
    if db.query(User).filter(User.username == clean_user).first():
        return templates.TemplateResponse(
            request=request,
            name="auth.html",
            context={"active_page": "auth", "mode": "register", "error": "Username already exists."},
            status_code=400,
        )
    user = User(username=clean_user, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    seed_sample_inventory(db, user_id=user.id)

    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(SESSION_COOKIE_NAME, str(user.id), httponly=True, samesite="lax")
    return response


@router.post("/logout")
def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response
