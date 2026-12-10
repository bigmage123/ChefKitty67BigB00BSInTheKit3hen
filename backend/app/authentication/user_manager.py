import logging
from typing import Optional, TYPE_CHECKING

from sqlalchemy import select, update

from fastapi_users import (
    BaseUserManager,
    IntegerIDMixin,
)

from config import settings
from models import User, Recipe
from authentication.email import (
    send_password_reset_email,
    send_verification_email,
)

if TYPE_CHECKING:
    from fastapi import Request

log = logging.getLogger(__name__)

DELETED_USER_EMAIL = "deleted-user@chefkitty.com"
OLD_DELETED_USER_EMAIL = "deleted-user@chefkitty.local"


async def ensure_deleted_user(session) -> User:
    result = await session.execute(select(User).where(User.email == DELETED_USER_EMAIL))
    deleted_user = result.scalar_one_or_none()

    if deleted_user:
        deleted_user.first_name = "Удаленный"
        deleted_user.last_name = "юзер"
        deleted_user.is_active = False
        deleted_user.is_superuser = False
        deleted_user.is_verified = True
        await session.commit()
        await session.refresh(deleted_user)
        return deleted_user

    result = await session.execute(select(User).where(User.email == OLD_DELETED_USER_EMAIL))
    deleted_user = result.scalar_one_or_none()

    if deleted_user:
        deleted_user.email = DELETED_USER_EMAIL
        deleted_user.first_name = "Удаленный"
        deleted_user.last_name = "юзер"
        deleted_user.is_active = False
        deleted_user.is_superuser = False
        deleted_user.is_verified = True
        await session.commit()
        await session.refresh(deleted_user)
        return deleted_user

    deleted_user = User(
        email=DELETED_USER_EMAIL,
        hashed_password="!deleted-user!",
        is_active=False,
        is_superuser=False,
        is_verified=True,
        first_name="Удаленный",
        last_name="юзер",
    )
    session.add(deleted_user)
    await session.commit()
    await session.refresh(deleted_user)
    return deleted_user


class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
    reset_password_token_secret = settings.access_token.reset_password_token_secret
    verification_token_secret = settings.access_token.verification_token_secret

    async def on_after_register(
        self,
        user: User,
        request: Optional["Request"] = None,
    ):
        log.info("User %r has registered.", user.id)
        await self.request_verify(user, request)

    async def on_after_request_verify(
        self,
        user: User,
        token: str,
        request: Optional["Request"] = None,
    ):
        try:
            await send_verification_email(user.email, token)
            log.info("Verification email sent to %r", user.email)
        except Exception as exc:
            log.exception("Could not send verification email to %r: %s", user.email, exc)

    async def on_after_forgot_password(
        self,
        user: User,
        token: str,
        request: Optional["Request"] = None,
    ):
        try:
            await send_password_reset_email(user.email, token)
            log.info("Password reset email sent to %r", user.email)
        except Exception as exc:
            log.exception("Could not send password reset email to %r: %s", user.email, exc)

    async def on_before_delete(
        self,
        user: User,
        request: Optional["Request"] = None,
    ):
        session = self.user_db.session
        deleted_user = await ensure_deleted_user(session)
        await session.execute(
            update(Recipe)
            .where(Recipe.author_id == user.id)
            .values(author_id=deleted_user.id)
        )
        await session.commit()
