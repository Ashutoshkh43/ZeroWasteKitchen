import hashlib
import hmac
import os
from typing import Optional

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.user import User

SESSION_COOKIE_NAME = "zwk_user_id"


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    if "$" not in stored_hash:
        return False
    salt, digest = stored_hash.split("$", 1)
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return hmac.compare_digest(candidate, digest)


def get_current_user(request: Request, db: Session) -> Optional[User]:
    """Return the logged-in User from session cookie, or None."""
    raw_id = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_id or not raw_id.isdigit():
        return None
    return db.query(User).filter(User.id == int(raw_id)).first()


def seed_demo_users(db: Session) -> None:
    """Create demo household accounts (password: 1234) with sample Indian inventory."""
    from app.services.meal_engine import seed_sample_inventory

    for uname in ("demo", "sharma_family", "patel_kitchen"):
        user = db.query(User).filter(User.username == uname).first()
        if not user:
            user = User(username=uname, password_hash=hash_password("1234"))
            db.add(user)
            db.commit()
            db.refresh(user)
        seed_sample_inventory(db, user_id=user.id)
