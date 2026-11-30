from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from authentication.fastapi_users import fastapi_users, current_active_superuser
from config import settings
from models import db_helper, User
from authentication.schemas.user import (
    UserRead,
    UserUpdate,
)

router = APIRouter(
    prefix=settings.url.users,
    tags=["Users"],
)


@router.get("/", response_model=list[UserRead])
async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(db_helper.session_getter),
    _: User = Depends(current_active_superuser),
):
    result = await session.execute(
        select(User)
        .order_by(User.id)
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


# /me
# /{id}
router.include_router(
    router=fastapi_users.get_users_router(
        UserRead,
        UserUpdate,
    ),
)
