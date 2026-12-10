from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


MealType = Literal["завтрак", "обед", "ужин", "перекус"]


class MealPlanRequest(BaseModel):
    cuisine: str = Field(..., min_length=1, max_length=100)
    allergens: List[str] = Field(
        default_factory=list,
        max_length=50,
        examples=[[]],
        description="Optional; omit this field or pass an empty array when there are no allergens.",
    )
    comment: Optional[str] = Field(None, max_length=2000)
    days: int = Field(..., ge=1, le=14)
    include_breakfast: bool
    include_lunch: bool
    include_dinner: bool
    include_snacks: bool
    snacks_per_day: Optional[int] = Field(None, ge=1, le=3)

    @field_validator("cuisine")
    @classmethod
    def validate_cuisine(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("cuisine must not be empty")
        return value

    @field_validator("allergens")
    @classmethod
    def validate_allergens(cls, values: List[str]) -> List[str]:
        normalized = [value.strip() for value in values]
        if any(not value for value in normalized):
            raise ValueError("allergen names must not be empty")
        if any(len(value) > 100 for value in normalized):
            raise ValueError("allergen names must be at most 100 characters")
        return normalized

    @model_validator(mode="after")
    def validate_meal_selection(self) -> "MealPlanRequest":
        if not any(
            (
                self.include_breakfast,
                self.include_lunch,
                self.include_dinner,
                self.include_snacks,
            )
        ):
            raise ValueError("at least one meal type must be selected")
        if self.include_snacks and self.snacks_per_day is None:
            raise ValueError("snacks_per_day is required when snacks are enabled")
        if not self.include_snacks and self.snacks_per_day is not None:
            raise ValueError("snacks_per_day must be omitted when snacks are disabled")
        return self


class Meal(BaseModel):
    day_number: int = Field(..., ge=1)
    meal_type: MealType
    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1, max_length=2000)
