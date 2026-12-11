import os
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
if os.getenv("VERCEL"):
    DATABASE_URL = "sqlite:////tmp/zerowaste_kitchen.db"
else:
    DATABASE_URL = f"sqlite:///{BASE_DIR / 'zerowaste_kitchen.db'}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Yield a SQLAlchemy database session and close it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    """Verify SQLite connectivity with a lightweight query."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True


def ensure_schema_columns() -> None:
    """Add any missing columns to existing SQLite tables without data loss."""
    migrations = [
        ("ingredients", "user_id", "INTEGER"),
        ("meal_plan_slots", "user_id", "INTEGER"),
        ("recipes", "image_url", "VARCHAR(255) DEFAULT '/static/images/kanda-poha.jpg'"),
        ("recipes", "calories", "INTEGER DEFAULT 350"),
        ("recipes", "protein_g", "INTEGER DEFAULT 12"),
        ("recipes", "carbs_g", "INTEGER DEFAULT 45"),
        ("recipes", "fat_g", "INTEGER DEFAULT 10"),
    ]
    with engine.begin() as conn:
        for table, col, col_type in migrations:
            existing = [
                row[1]
                for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            ]
            if existing and col not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
