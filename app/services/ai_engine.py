import os
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.models.ingredient import Ingredient
from app.services.expiry_engine import get_expiry_status

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"


def _load_groq_api_key() -> str:
    """Read GROQ_API_KEY from environment or local .env file."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    if key:
        return key

    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "GROQ_API_KEY":
                return v.strip().strip('"').strip("'")
    return ""


def _fallback_suggestion(expiring_names: list[str], available_names: list[str]) -> dict:
    if expiring_names:
        items_str = ", ".join(expiring_names[:3])
        text = (
            f"Priority tip: Use {items_str} today in Kanda Poha, Masala Omelette, or Dal Tadka. "
            "Store leftover chopped herbs in an airtight box lined with a paper towel."
        )
    elif available_names:
        items_str = ", ".join(available_names[:3])
        text = (
            f"You have {items_str} in stock. Try pairing them with rice or roti for a quick "
            "zero-waste Indian meal for four."
        )
    else:
        text = (
            "Add your kitchen ingredients first so ZeroWaste AI can suggest Indian recipes "
            "that use up near-expiry items."
        )
    return {"source": "fallback", "suggestion": text}


def get_realtime_indian_suggestions(db: Session) -> dict:
    """Generate real-time Indian zero-waste meal suggestions via Groq API with fallback."""
    ingredients = db.query(Ingredient).all()
    expiring_names: list[str] = []
    available_names: list[str] = []

    for ing in ingredients:
        status = get_expiry_status(ing.expiry_date)["status"]
        if status == "expired":
            continue
        label = f"{ing.name} ({ing.quantity} {ing.unit})"
        available_names.append(label)
        if status == "expiring_soon":
            expiring_names.append(ing.name)

    api_key = _load_groq_api_key()
    if not api_key:
        return _fallback_suggestion(expiring_names, available_names)

    prompt = (
        "You are an Indian home-cooking zero-waste assistant for a family of four. "
        f"Available non-expired ingredients: {', '.join(available_names) or 'None'}. "
        f"Expiring soon (use first): {', '.join(expiring_names) or 'None'}. "
        "Give 2 concise, practical Indian meal or storage tips in under 80 words."
    )

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                GROQ_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.4,
                    "max_tokens": 160,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"].strip()
            return {"source": "groq", "suggestion": content}
    except Exception:
        return _fallback_suggestion(expiring_names, available_names)


def chat_with_ai(db: Session, user_message: str, user_id: int | None = None) -> dict:
    """Interactive chatbot response using Groq API with inventory context and fallback."""
    clean_msg = user_message.strip()
    if not clean_msg:
        return {"source": "fallback", "reply": "Please ask a question about your ingredients, Indian recipes, or nutrition."}

    query = db.query(Ingredient)
    if user_id is not None:
        query = query.filter(Ingredient.user_id == user_id)
    else:
        query = query.filter(Ingredient.user_id.is_(None))

    available = []
    expiring = []
    for ing in query.all():
        status = get_expiry_status(ing.expiry_date)["status"]
        if status == "expired":
            continue
        available.append(f"{ing.name} ({ing.quantity} {ing.unit})")
        if status == "expiring_soon":
            expiring.append(ing.name)

    api_key = _load_groq_api_key()
    if not api_key:
        if expiring:
            return {
                "source": "fallback",
                "reply": f"You have {', '.join(expiring[:3])} expiring soon! Try making Kanda Poha, Masala Omelette, or Dal Tadka to use them up.",
            }
        return {
            "source": "fallback",
            "reply": f"Based on your kitchen ({', '.join(available[:4]) or 'no items yet'}), you can plan balanced Indian meals like Dal Tadka, Paneer Bhurji, or Veg Pulao.",
        }

    system_prompt = (
        "You are ZeroWaste Kitchen AI, a helpful Indian home-cooking & nutrition assistant. "
        f"User's available ingredients: {', '.join(available) or 'None'}. "
        f"Expiring soon: {', '.join(expiring) or 'None'}. "
        "Answer concisely in 2-4 sentences."
    )
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(
                GROQ_API_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": clean_msg},
                    ],
                    "temperature": 0.5,
                    "max_tokens": 200,
                },
            )
            resp.raise_for_status()
            return {"source": "groq", "reply": resp.json()["choices"][0]["message"]["content"].strip()}
    except httpx.HTTPStatusError as exc:
        return {
            "source": "fallback",
            "reply": f"Groq API returned status {exc.response.status_code}. Please verify GROQ_API_KEY in .env.",
        }
    except Exception as exc:
        return {
            "source": "fallback",
            "reply": f"Could not reach Groq ({type(exc).__name__}). Check your internet connection or GROQ_API_KEY in .env.",
        }
