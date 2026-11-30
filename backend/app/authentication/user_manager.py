import logging
from typing import Optional, TYPE_CHECKING

from fastapi_users import (
    BaseUserManager,
    IntegerIDMixin,
)

from config import settings
from models import User
from authentication.email import (
    send_password_reset_email,
    send_verification_email,
)

if TYPE_CHECKING:
    from fastapi import Request

log = logging.getLogger(__name__)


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
