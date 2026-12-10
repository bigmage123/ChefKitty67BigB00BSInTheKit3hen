import time

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import select

from conftest import create_account
from models import RecipeAllergen, RecipeIngredient, db_helper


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
    assert response.json()["is_active"] is True
    assert response.json()["is_superuser"] is False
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


@pytest.mark.asyncio
async def test_unverified_user_must_verify_email_before_login(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    verification_tokens: list[str] = []

    async def capture_verification_email(email: str, token: str) -> None:
        verification_tokens.append(token)

    monkeypatch.setattr(
        "authentication.user_manager.send_verification_email",
        capture_verification_email,
    )
    credentials = {
        "email": "verification@example.com",
        "password": "correct-horse-battery",
        "first_name": "Test",
        "last_name": "User",
    }

    registered = await client.post("/api/auth/register", json=credentials)
    assert registered.status_code == 201
    assert registered.json()["is_verified"] is False
    assert len(verification_tokens) == 1

    unverified_login = await client.post(
        "/api/auth/login",
        data={
            "username": credentials["email"],
            "password": credentials["password"],
        },
    )
    assert unverified_login.status_code == 400

    verified = await client.post(
        "/api/auth/verify",
        json={"token": verification_tokens[0]},
    )
    assert verified.status_code == 200
    assert verified.json()["is_verified"] is True

    verified_login = await client.post(
        "/api/auth/login",
        data={
            "username": credentials["email"],
            "password": credentials["password"],
        },
    )
    assert verified_login.status_code == 200


@pytest.mark.asyncio
async def test_forgot_password_resets_password(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    email = "password-reset@example.com"
    await create_account(client, email)
    reset_tokens: list[str] = []

    async def capture_reset_email(to_email: str, token: str) -> None:
        reset_tokens.append(token)

    monkeypatch.setattr(
        "authentication.user_manager.send_password_reset_email",
        capture_reset_email,
    )

    requested = await client.post(
        "/api/auth/forgot-password",
        json={"email": email},
    )
    assert requested.status_code == 202
    assert len(reset_tokens) == 1

    reset = await client.post(
        "/api/auth/reset-password",
        json={"token": reset_tokens[0], "password": "new-correct-password"},
    )
    assert reset.status_code == 200

    old_password_login = await client.post(
        "/api/auth/login",
        data={"username": email, "password": "correct-horse-battery"},
    )
    new_password_login = await client.post(
        "/api/auth/login",
        data={"username": email, "password": "new-correct-password"},
    )
    assert old_password_login.status_code == 400
    assert new_password_login.status_code == 200


@pytest.mark.asyncio
async def test_user_can_logout(client: AsyncClient) -> None:
    _, headers = await create_account(client, "logout@example.com")

    response = await client.post("/api/auth/logout", headers=headers)

    assert response.status_code == 204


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
        ("GET", "/api/recipes/", "guest", 200),
        ("GET", "/api/recipes/", "user", 200),
        ("GET", "/api/recipes/", "admin", 200),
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
        json={
            "title": "Updated soup",
            "description": "Revised description",
            "cooking_time": 25,
            "difficulty": 3,
        },
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated soup"
    assert updated.json()["description"] == "Revised description"
    assert updated.json()["cooking_time"] == 25
    assert updated.json()["difficulty"] == 3

    deleted = await client.delete(f"/api/recipes/{recipe_id}", headers=headers)
    assert deleted.status_code == 204
    assert (await client.get(f"/api/recipes/{recipe_id}")).status_code == 404
    assert (await client.get("/api/recipes/")).json() == []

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
async def test_recipe_details_include_cuisine_allergens_and_ingredients(
    client: AsyncClient,
) -> None:
    _, headers = await create_account(client, "recipe-details@example.com")
    _, admin_headers = await create_account(
        client,
        "recipe-details-admin@example.com",
        is_superuser=True,
    )
    cuisine_response = await client.post(
        "/api/cuisines/",
        json={"name": "Italian"},
        headers=admin_headers,
    )
    allergen_response = await client.post(
        "/api/allergens/",
        json={"name": "Gluten"},
        headers=admin_headers,
    )
    ingredient_response = await client.post(
        "/api/ingredients/",
        json={"name": "Pasta"},
    )
    assert cuisine_response.status_code == 201, cuisine_response.text
    assert allergen_response.status_code == 201, allergen_response.text
    assert ingredient_response.status_code == 201, ingredient_response.text
    cuisine = cuisine_response.json()
    allergen = allergen_response.json()
    ingredient = ingredient_response.json()

    created = await client.post(
        "/api/recipes/",
        headers=headers,
        json=recipe_payload(
            cuisine_id=cuisine["id"],
            allergen_ids=[allergen["id"]],
            ingredients=[
                {
                    "ingredient_id": ingredient["id"],
                    "quantity": 200,
                    "measurement": 1,
                }
            ],
        ),
    )

    assert created.status_code == 201
    recipe = created.json()
    assert recipe["cuisine"] == cuisine
    assert recipe["allergens"] == [allergen]
    assert recipe["ingredients"] == [
        {
            "id": ingredient["id"],
            "name": "Pasta",
            "quantity": 200.0,
            "measurement": 1,
        }
    ]
    assert recipe["author"]["id"]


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


@pytest.mark.asyncio
async def test_admin_can_delete_another_users_recipe(client: AsyncClient) -> None:
    _, owner_headers = await create_account(client, "admin-delete-owner@example.com")
    _, admin_headers = await create_account(
        client,
        "recipe-admin@example.com",
        is_superuser=True,
    )
    created = await client.post(
        "/api/recipes/",
        json=recipe_payload(),
        headers=owner_headers,
    )
    recipe_id = created.json()["id"]

    deleted = await client.delete(
        f"/api/recipes/{recipe_id}",
        headers=admin_headers,
    )

    assert deleted.status_code == 204
    assert (await client.get(f"/api/recipes/{recipe_id}")).status_code == 404


@pytest.mark.asyncio
async def test_delete_recipe_removes_allergen_and_ingredient_links(
    client: AsyncClient,
) -> None:
    _, owner_headers = await create_account(client, "delete-linked-recipe@example.com")
    _, admin_headers = await create_account(
        client,
        "delete-linked-recipe-admin@example.com",
        is_superuser=True,
    )
    allergen_response = await client.post(
        "/api/allergens/",
        json={"name": "Delete test allergen"},
        headers=admin_headers,
    )
    ingredient_response = await client.post(
        "/api/ingredients/",
        json={"name": "Delete test ingredient"},
    )
    assert allergen_response.status_code == 201, allergen_response.text
    assert ingredient_response.status_code == 201, ingredient_response.text

    created = await client.post(
        "/api/recipes/",
        headers=owner_headers,
        json=recipe_payload(
            allergen_ids=[allergen_response.json()["id"]],
            ingredients=[
                {
                    "ingredient_id": ingredient_response.json()["id"],
                    "quantity": 1,
                    "measurement": 1,
                }
            ],
        ),
    )
    assert created.status_code == 201, created.text
    recipe_id = created.json()["id"]

    deleted = await client.delete(
        f"/api/recipes/{recipe_id}",
        headers=owner_headers,
    )

    assert deleted.status_code == 204
    async with db_helper.session_factory() as session:
        assert await session.scalar(
            select(RecipeAllergen).where(RecipeAllergen.recipe_id == recipe_id)
        ) is None
        assert await session.scalar(
            select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
        ) is None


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

    exact_match = await client.get(
        "/api/recipes/paginated/",
        params={"name__like": "Tomato soup", "size": 10},
    )
    assert exact_match.status_code == 200
    assert exact_match.json()["total"] == 1
    assert exact_match.json()["items"][0]["title"] == "Tomato soup"


@pytest.mark.parametrize(
    ("sort", "expected_titles"),
    [
        ("title", ["Alpha", "Bravo", "Charlie"]),
        ("-title", ["Charlie", "Bravo", "Alpha"]),
        ("cooking_time", ["Charlie", "Alpha", "Bravo"]),
        ("-cooking_time", ["Bravo", "Alpha", "Charlie"]),
        ("difficulty", ["Bravo", "Charlie", "Alpha"]),
        ("-difficulty", ["Alpha", "Charlie", "Bravo"]),
    ],
)
@pytest.mark.asyncio
async def test_recipe_sorting_by_title_time_and_difficulty(
    client: AsyncClient,
    sort: str,
    expected_titles: list[str],
) -> None:
    _, headers = await create_account(
        client,
        f"sorting-{sort.replace('-', 'desc-')}@example.com",
    )
    records = [
        ("Alpha", 20, 5),
        ("Bravo", 40, 1),
        ("Charlie", 10, 3),
    ]
    for title, cooking_time, difficulty in records:
        created = await client.post(
            "/api/recipes/",
            headers=headers,
            json=recipe_payload(
                title=title,
                cooking_time=cooking_time,
                difficulty=difficulty,
            ),
        )
        assert created.status_code == 201

    response = await client.get(
        "/api/recipes/paginated/",
        params={"sort": sort, "page": 1, "size": 10},
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["items"]] == expected_titles


@pytest.mark.asyncio
async def test_user_can_add_and_view_ingredients(client: AsyncClient) -> None:
    _, headers = await create_account(client, "ingredients-user@example.com")
    created = await client.post(
        "/api/ingredients/",
        headers=headers,
        json={"name": "Chickpea"},
    )
    assert created.status_code == 201
    ingredient = created.json()

    listing = await client.get("/api/ingredients/")
    assert listing.status_code == 200
    assert ingredient in listing.json()

    detail = await client.get(f"/api/ingredients/{ingredient['id']}")
    assert detail.status_code == 200
    assert detail.json() == ingredient


@pytest.mark.asyncio
async def test_filter_recipes_by_single_ingredient(client: AsyncClient) -> None:
    _, headers = await create_account(client, "single-ingredient-filter@example.com")
    tomato = (await client.post("/api/ingredients/", json={"name": "Tomato"})).json()
    rice = (await client.post("/api/ingredients/", json={"name": "Rice"})).json()

    for title, ingredient_id in (
        ("Tomato soup", tomato["id"]),
        ("Rice bowl", rice["id"]),
    ):
        created = await client.post(
            "/api/recipes/",
            headers=headers,
            json=recipe_payload(
                title=title,
                ingredients=[
                    {"ingredient_id": ingredient_id, "quantity": 1, "measurement": 1}
                ],
            ),
        )
        assert created.status_code == 201

    response = await client.get(
        "/api/recipes/paginated/",
        params={"ingredient_id": tomato["id"], "size": 10},
    )
    assert response.status_code == 200
    assert [item["title"] for item in response.json()["items"]] == ["Tomato soup"]


@pytest.mark.asyncio
async def test_filter_recipes_by_any_selected_ingredient(
    client: AsyncClient,
) -> None:
    _, headers = await create_account(client, "all-ingredients-filter@example.com")
    tomato = (await client.post("/api/ingredients/", json={"name": "Tomato"})).json()
    basil = (await client.post("/api/ingredients/", json={"name": "Basil"})).json()
    rice = (await client.post("/api/ingredients/", json={"name": "Rice"})).json()

    for title, ingredient_ids in (
        ("Tomato basil", [tomato["id"], basil["id"]]),
        ("Tomato rice", [tomato["id"], rice["id"]]),
        ("Basil rice", [basil["id"], rice["id"]]),
    ):
        created = await client.post(
            "/api/recipes/",
            headers=headers,
            json=recipe_payload(
                title=title,
                ingredients=[
                    {"ingredient_id": ingredient_id, "quantity": 1, "measurement": 1}
                    for ingredient_id in ingredient_ids
                ],
            ),
        )
        assert created.status_code == 201

    response = await client.get(
        "/api/recipes/paginated/",
        params=[
            ("ingredient_id", tomato["id"]),
            ("ingredient_id", basil["id"]),
            ("size", 10),
        ],
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert {item["title"] for item in response.json()["items"]} == {
        "Tomato basil",
        "Tomato rice",
        "Basil rice",
    }


@pytest.mark.asyncio
async def test_user_can_view_and_update_own_profile_password(
    client: AsyncClient,
) -> None:
    _, headers = await create_account(client, "profile@example.com")
    profile = await client.get("/api/users/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["email"] == "profile@example.com"

    updated = await client.patch(
        "/api/users/me",
        headers=headers,
        json={"password": "updated-correct-password"},
    )
    assert updated.status_code == 200

    old_password_login = await client.post(
        "/api/auth/login",
        data={"username": "profile@example.com", "password": "correct-horse-battery"},
    )
    new_password_login = await client.post(
        "/api/auth/login",
        data={
            "username": "profile@example.com",
            "password": "updated-correct-password",
        },
    )
    assert old_password_login.status_code == 400
    assert new_password_login.status_code == 200


@pytest.mark.asyncio
async def test_admin_can_manage_users(client: AsyncClient) -> None:
    target_id, _ = await create_account(client, "managed-user@example.com")
    _, member_headers = await create_account(client, "member-manager@example.com")
    _, admin_headers = await create_account(
        client,
        "user-admin@example.com",
        is_superuser=True,
    )

    member_update = await client.patch(
        f"/api/users/{target_id}",
        headers=member_headers,
        json={"email": "unauthorized-update@example.com"},
    )
    member_delete = await client.delete(
        f"/api/users/{target_id}",
        headers=member_headers,
    )
    assert member_update.status_code == 403
    assert member_delete.status_code == 403

    updated = await client.patch(
        f"/api/users/{target_id}",
        headers=admin_headers,
        json={"email": "managed-user-updated@example.com"},
    )
    assert updated.status_code == 200
    assert updated.json()["email"] == "managed-user-updated@example.com"

    deleted = await client.delete(
        f"/api/users/{target_id}",
        headers=admin_headers,
    )
    assert deleted.status_code == 204
    users = await client.get("/api/users/", headers=admin_headers)
    assert all(user["id"] != target_id for user in users.json())


@pytest.mark.parametrize(
    ("resource", "original_name", "updated_name"),
    [
        ("cuisines", "Test cuisine", "Updated cuisine"),
        ("allergens", "Test allergen", "Updated allergen"),
        ("ingredients", "Test ingredient", "Updated ingredient"),
    ],
)
@pytest.mark.asyncio
async def test_admin_can_manage_reference_data(
    client: AsyncClient,
    resource: str,
    original_name: str,
    updated_name: str,
) -> None:
    _, admin_headers = await create_account(
        client,
        f"admin-{resource}@example.com",
        is_superuser=True,
    )
    created = await client.post(
        f"/api/{resource}/",
        headers=admin_headers,
        json={"name": original_name},
    )
    assert created.status_code == 201
    resource_id = created.json()["id"]

    detail = await client.get(f"/api/{resource}/{resource_id}")
    assert detail.status_code == 200
    assert detail.json()["name"] == original_name

    listing = await client.get(f"/api/{resource}/")
    assert listing.status_code == 200
    assert created.json() in listing.json()

    updated = await client.put(
        f"/api/{resource}/{resource_id}",
        headers=admin_headers,
        json={"name": updated_name},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == updated_name

    deleted = await client.delete(
        f"/api/{resource}/{resource_id}",
        headers=admin_headers,
    )
    assert deleted.status_code == 204
    assert (await client.get(f"/api/{resource}/{resource_id}")).status_code == 404
