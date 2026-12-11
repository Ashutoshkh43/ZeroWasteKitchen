from sqlalchemy import Column, ForeignKey, Float, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Recipe(Base):
    """Built-in recipe used by the deterministic meal planner."""

    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, unique=True)
    meal_type = Column(String(30), nullable=False, index=True)  # breakfast, lunch, dinner
    instructions = Column(Text, nullable=False)
    servings = Column(Integer, nullable=False, default=2)
    image_url = Column(String(255), nullable=False, default="/static/images/indian-dish.svg")
    calories = Column(Integer, nullable=False, default=350)
    protein_g = Column(Integer, nullable=False, default=12)
    carbs_g = Column(Integer, nullable=False, default=45)
    fat_g = Column(Integer, nullable=False, default=10)

    ingredients = relationship(
        "RecipeIngredient",
        back_populates="recipe",
        cascade="all, delete-orphan",
    )


class RecipeIngredient(Base):
    """Ingredient requirement for a recipe at its base serving count."""

    __tablename__ = "recipe_ingredients"

    id = Column(Integer, primary_key=True, index=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False)
    ingredient_name = Column(String(120), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(30), nullable=False)

    recipe = relationship("Recipe", back_populates="ingredients")


class MealPlanSlot(Base):
    """Persisted meal slot for the 3-day household meal plan."""

    __tablename__ = "meal_plan_slots"

    id = Column(Integer, primary_key=True, index=True)
    day = Column(Integer, nullable=False)  # 1, 2, 3
    meal_type = Column(String(30), nullable=False)  # breakfast, lunch, dinner
    recipe_id = Column(Integer, ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False)
    reason = Column(String(255), nullable=False, default="")
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)

    recipe = relationship("Recipe")
