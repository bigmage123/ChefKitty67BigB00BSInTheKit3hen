from typing import List

from fastapi import APIRouter, Depends

from authentication.fastapi_users import current_active_verified_user
from models import User
from schemas.meal_plan import Meal, MealPlanRequest
from services.meal_plan_service import generate_meal_plan


router = APIRouter(
    tags=["Meal plans"],
    prefix="/meal-plans",
)


@router.post("/generate", response_model=List[Meal])
async def generate_meal_plan_endpoint(
    request: MealPlanRequest,
    user: User = Depends(current_active_verified_user),
) -> List[Meal]:
    return await generate_meal_plan(request)
