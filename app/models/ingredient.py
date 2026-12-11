from sqlalchemy import Column, Date, Float, ForeignKey, Integer, String

from app.database import Base


class Ingredient(Base):
    """Represents an ingredient currently tracked in the household kitchen."""

    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    quantity = Column(Float, nullable=False)
    unit = Column(String(30), nullable=False)
    expiry_date = Column(Date, nullable=True)
    category = Column(String(50), nullable=False, default="pantry")
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
