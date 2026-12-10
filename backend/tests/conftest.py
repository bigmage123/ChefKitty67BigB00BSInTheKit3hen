import os
from collections.abc import AsyncIterator
from pathlib import Path
import sys

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient


BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND / "app"))

os.environ["APP_CONFIG__DB__URL"] = "sqlite+aiosqlite://"
os.environ["APP_CONFIG__DB__ECHO"] = "false"
os.environ["APP_CONFIG__EMAIL__ENABLED"] = "false"
os.environ["APP_CONFIG__ACCESS_TOKEN__JWT_SECRET"] = "test-jwt-secret"
os.environ["APP_CONFIG__ACCESS_TOKEN__RESET_PASSWORD_TOKEN_SECRET"] = (
    "test-reset-password-secret"
)
os.environ["APP_CONFIG__ACCESS_TOKEN__VERIFICATION_TOKEN_SECRET"] = (
    "test-verification-secret"
)

from main import main_app
from models import User, db_helper
from sqlalchemy import select


@pytest_asyncio.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    async def skip_verification_email(email: str, token: str) -> None:
        return None

    monkeypatch.setattr(
        "authentication.user_manager.send_verification_email",
        skip_verification_email,
    )

    async with main_app.router.lifespan_context(main_app):
        async with AsyncClient(
            transport=ASGITransport(app=main_app),
            base_url="http://test",
        ) as test_client:
            yield test_client


async def create_account(
    client: AsyncClient,
    email: str,
    *,
    is_superuser: bool = False,
) -> tuple[int, dict[str, str]]:
    password = "correct-horse-battery"
    response = await client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": password,
            "first_name": "Test",
            "last_name": "User",
        },
    )
    assert response.status_code == 201, response.text
    user_id = response.json()["id"]

    async with db_helper.session_factory() as session:
        user = await session.scalar(select(User).where(User.id == user_id))
        assert user is not None
        user.is_verified = True
        user.is_superuser = is_superuser
        await session.commit()

    response = await client.post(
        "/api/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return user_id, {"Authorization": f"Bearer {token}"}
