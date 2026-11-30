from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from authentication.fastapi_users import fastapi_users
from authentication.backend import authentication_backend
from config import settings
from authentication.schemas.user import (
    UserRead,
    UserCreate,
)
from authentication.helper.user_manager import get_user_manager
from authentication.user_manager import UserManager
from fastapi_users.exceptions import InvalidVerifyToken

router = APIRouter(
    prefix=settings.url.auth,
    tags=["Auth"],
)

# /login
# /logout
router.include_router(
    router=fastapi_users.get_auth_router(
        authentication_backend,
        requires_verification=True,
    ),
)


# /register
router.include_router(
    router=fastapi_users.get_register_router(
        UserRead,
        UserCreate,
    ),
)

# /request-verify-token
# /verify
router.include_router(
    router=fastapi_users.get_verify_router(UserRead),
)


@router.get("/verify", response_model=UserRead)
async def verify_from_email(
    token: str,
    request: Request,
    user_manager: Annotated[UserManager, Depends(get_user_manager)],
):
    try:
        user = await user_manager.verify(token, request)
        return user
    except InvalidVerifyToken as exc:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token") from exc


# /forgot-password
# /reset-password
router.include_router(
    router=fastapi_users.get_reset_password_router(),
)
