from fastapi import APIRouter

from config import settings

from .auth import router as auth_router
from .users import router as users_router
from .recipes import router as recipes_router
from .cuisines import router as cuisines_router
from .allergens import router as allergens_router
from .ingredients import router as ingredients_router
from .meal_plans import router as meal_plans_router

router = APIRouter(
    prefix=settings.url.prefix,
)
router.include_router(recipes_router)
router.include_router(cuisines_router)
router.include_router(allergens_router)
router.include_router(ingredients_router)
router.include_router(meal_plans_router)
router.include_router(auth_router)
router.include_router(users_router)
