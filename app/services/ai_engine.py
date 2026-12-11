import os
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.models.ingredient import Ingredient
from app.services.expiry_engine import get_expiry_status

TOKENROUTER_URL = "https://api.tokenrouter.com/v1/chat/completions"
TOKENROUTER_MODEL = "deepseek/deepseek-v4.1-flash-1017-free"

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"


def _load_env_vars() -> dict[str, str]:
    """Read API keys from environment or local .env file."""
    keys = {}
    for name in ("api_key_thunderclient", "GROQ_API_KEY", "GEMINI_API_KEY"):
        val = os.getenv(name, "").strip()
        if val:
            keys[name] = val

    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k in {"api_key_thunderclient", "GROQ_API_KEY", "GEMINI_API_KEY"} and k not in keys:
                val = v.strip().strip('"').strip("'")
                if val:
                    keys[k] = val
    return keys


def _call_providers(system_prompt: str, user_prompt: str) -> tuple[str, str] | None:
    """Try TokenRouter, Groq, and Gemini in order; return (source, text) or None if all fail."""
    keys = _load_env_vars()

    if "api_key_thunderclient" in keys:
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(
                    TOKENROUTER_URL,
                    headers={"Authorization": f"Bearer {keys['api_key_thunderclient']}", "Content-Type": "application/json"},
                    json={
                        "model": TOKENROUTER_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.4,
                        "max_tokens": 200,
                    },
                )
                resp.raise_for_status()
                return "tokenrouter", resp.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass

    if "GROQ_API_KEY" in keys:
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(
                    GROQ_URL,
                    headers={"Authorization": f"Bearer {keys['GROQ_API_KEY']}", "Content-Type": "application/json"},
                    json={
                        "model": GROQ_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.4,
                        "max_tokens": 200,
                    },
                )
                resp.raise_for_status()
                return "groq", resp.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass

    if "GEMINI_API_KEY" in keys:
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(
                    f"{GEMINI_URL}?key={keys['GEMINI_API_KEY']}",
                    headers={"Content-Type": "application/json"},
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                return "gemini", text
        except Exception:
            pass

    return None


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
    """Generate real-time Indian zero-waste meal suggestions via TokenRouter, Groq, or Gemini."""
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

    system_prompt = "You are an Indian home-cooking zero-waste assistant for a family of four."
    user_prompt = (
        f"Available non-expired ingredients: {', '.join(available_names) or 'None'}. "
        f"Expiring soon (use first): {', '.join(expiring_names) or 'None'}. "
        "Give 2 concise, practical Indian meal or storage tips in under 80 words."
    )
    result = _call_providers(system_prompt, user_prompt)
    if result:
        return {"source": result[0], "suggestion": result[1]}
    return _fallback_suggestion(expiring_names, available_names)


def chat_with_ai(db: Session, user_message: str, user_id: int | None = None) -> dict:
    """Interactive chatbot response trying TokenRouter, Groq, and Gemini before fallback."""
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

    system_prompt = (
        "You are ZeroWaste Kitchen AI, a helpful Indian home-cooking & nutrition assistant. "
        f"User's available ingredients: {', '.join(available) or 'None'}. "
        f"Expiring soon: {', '.join(expiring) or 'None'}. "
        "Answer concisely in 2-4 sentences."
    )
    result = _call_providers(system_prompt, clean_msg)
    if result:
        return {"source": result[0], "reply": result[1]}

    return {
        "source": "fallback",
        "reply": "All three AI providers (TokenRouter, Groq, Gemini) could not be reached. Please check your API keys in .env.",
    }
