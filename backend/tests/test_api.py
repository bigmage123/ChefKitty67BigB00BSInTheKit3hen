import time

import jwt
import pytest
from httpx import AsyncClient

from conftest import create_account


def recipe_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "title": "Tomato soup",
        "description": "A simple soup",
        "cooking_time": 30,
        "difficulty": 2,
    }
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_register_and_reject_duplicate_email(client: AsyncClient) -> None:
    user = {
        "email": "register@example.com",
        "password": "correct-horse-battery",
        "first_name": "Ada",
        "last_name": "Lovelace",
    }

    response = await client.post("/api/auth/register", json=user)

    assert response.status_code == 201
    assert response.json()["email"] == user["email"]
    assert response.json()["is_verified"] is False

    duplicate = await client.post("/api/auth/register", json=user)
    assert duplicate.status_code == 400


@pytest.mark.asyncio
async def test_login_accepts_correct_password(client: AsyncClient) -> None:
    _, _ = await create_account(client, "login@example.com")

    response = await client.post(
        "/api/auth/login",
        data={
            "username": "login@example.com",
            "password": "correct-horse-battery",
        },
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


@pytest.mark.asyncio
async def test_login_rejects_wrong_password(client: AsyncClient) -> None:
    await create_account(client, "wrong-password@example.com")

    response = await client.post(
        "/api/auth/login",
        data={"username": "wrong-password@example.com", "password": "incorrect"},
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "token",
    [
        "not.a.valid-token",
        pytest.param(
            jwt.encode(
                {
                    "sub": "1",
                    "aud": "fastapi-users:auth",
                    "exp": int(time.time()) - 60,
                },
                "SECRET",
                algorithm="HS256",
            ),
            id="expired",
        ),
    ],
)
@pytest.mark.asyncio
async def test_me_rejects_forged_and_expired_tokens(
    client: AsyncClient,
    token: str,
) -> None:
    response = await client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "endpoint", "role", "expected_status"),
    [
        ("GET", "/api/users/", "guest", 401),
        ("GET", "/api/users/", "user", 403),
        ("GET", "/api/users/", "admin", 200),
        ("GET", "/api/users/me", "guest", 401),
        ("GET", "/api/users/me", "user", 200),
        ("GET", "/api/users/me", "admin", 200),
        ("GET", "/api/users/{user_id}", "guest", 401),
        ("GET", "/api/users/{user_id}", "user", 403),
        ("GET", "/api/users/{user_id}", "admin", 200),
        ("POST", "/api/recipes/", "guest", 401),
        ("POST", "/api/recipes/", "user", 201),
        ("POST", "/api/recipes/", "admin", 201),
    ],
)
@pytest.mark.asyncio
async def test_user_endpoint_permissions_by_role(
    client: AsyncClient,
    method: str,
    endpoint: str,
    role: str,
    expected_status: int,
) -> None:
    target_id, _ = await create_account(client, "target@example.com")
    _, user_headers = await create_account(client, "member@example.com")
    _, admin_headers = await create_account(
        client,
        "admin@example.com",
        is_superuser=True,
    )
    headers = {"guest": None, "user": user_headers, "admin": admin_headers}[role]
    path = endpoint.format(user_id=target_id)

    if method == "POST":
        response = await client.post(path, headers=headers, json=recipe_payload())
    else:
        response = await client.get(path, headers=headers)

    assert response.status_code == expected_status


@pytest.mark.asyncio
async def test_recipe_crud_and_missing_recipe_returns_404(
    client: AsyncClient,
) -> None:
    _, headers = await create_account(client, "recipe-crud@example.com")

    created = await client.post(
        "/api/recipes/",
        json=recipe_payload(),
        headers=headers,
    )
    assert created.status_code == 201
    recipe_id = created.json()["id"]
    assert created.json()["title"] == "Tomato soup"

    listed = await client.get("/api/recipes/")
    assert [recipe["id"] for recipe in listed.json()] == [recipe_id]

    fetched = await client.get(f"/api/recipes/{recipe_id}")
    assert fetched.status_code == 200

    updated = await client.put(
        f"/api/recipes/{recipe_id}",
        json={"title": "Updated soup"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated soup"

    deleted = await client.delete(f"/api/recipes/{recipe_id}", headers=headers)
    assert deleted.status_code == 204
    assert (await client.get(f"/api/recipes/{recipe_id}")).status_code == 404

    assert (await client.get("/api/recipes/9999")).status_code == 404
    assert (
        await client.put(
            "/api/recipes/9999",
            json={"title": "Missing"},
            headers=headers,
        )
    ).status_code == 404
    assert (
        await client.delete("/api/recipes/9999", headers=headers)
    ).status_code == 404


@pytest.mark.asyncio
async def test_user_cannot_update_or_delete_another_users_recipe(
    client: AsyncClient,
) -> None:
    _, owner_headers = await create_account(client, "owner@example.com")
    _, other_headers = await create_account(client, "other@example.com")
    created = await client.post(
        "/api/recipes/",
        json=recipe_payload(),
        headers=owner_headers,
    )
    recipe_id = created.json()["id"]

    update = await client.put(
        f"/api/recipes/{recipe_id}",
        json={"title": "Unauthorized change"},
        headers=other_headers,
    )
    delete = await client.delete(
        f"/api/recipes/{recipe_id}",
        headers=other_headers,
    )

    assert update.status_code == 403
    assert delete.status_code == 403
    remaining = await client.get(f"/api/recipes/{recipe_id}")
    assert remaining.status_code == 200
    assert remaining.json()["title"] == "Tomato soup"


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {"title": ""},
        {"cooking_time": 0},
        {"difficulty": 6},
        {"ingredients": [{"ingredient_id": 1, "quantity": 0, "measurement": 1}]},
        {"ingredients": [{"ingredient_id": 1, "quantity": 1, "measurement": 4}]},
    ],
)
@pytest.mark.asyncio
async def test_recipe_validation_returns_422(
    client: AsyncClient,
    invalid_payload: dict[str, object],
) -> None:
    _, headers = await create_account(client, "validation@example.com")

    response = await client.post(
        "/api/recipes/",
        json=recipe_payload(**invalid_payload),
        headers=headers,
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_recipe_search_and_pagination(client: AsyncClient) -> None:
    _, headers = await create_account(client, "search@example.com")
    for title in ("Tomato soup", "Pumpkin soup", "Apple pie"):
        response = await client.post(
            "/api/recipes/",
            json=recipe_payload(title=title),
            headers=headers,
        )
        assert response.status_code == 201

    search = await client.get(
        "/api/recipes/paginated/",
        params={"name__like": "soup", "page": 1, "size": 1, "sort": "title"},
    )

    assert search.status_code == 200
    assert search.json()["total"] == 2
    assert search.json()["page"] == 1
    assert search.json()["size"] == 1
    assert len(search.json()["items"]) == 1
    assert search.json()["items"][0]["title"] == "Pumpkin soup"
