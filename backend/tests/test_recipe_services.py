import pytest
from httpx import AsyncClient
from sqlalchemy import select

from api.recipe_utils import (
    build_recipe_response,
    build_recipe_response_selective,
)
from conftest import create_account
from models import Recipe, db_helper


def recipe_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "title": "Test pasta",
        "description": "Pasta with sauce",
        "cooking_time": 25,
        "difficulty": 2,
    }
    payload.update(overrides)
    return payload


@pytest.mark.asyncio
async def test_recipe_ingredient_endpoint_supports_includes_and_field_selection(
    client: AsyncClient,
) -> None:
    _, author_headers = await create_account(client, "service-author@example.com")
    _, admin_headers = await create_account(
        client,
        "service-admin@example.com",
        is_superuser=True,
    )
    cuisine = (
        await client.post(
            "/api/cuisines/",
            headers=admin_headers,
            json={"name": "Service cuisine"},
        )
    ).json()
    allergen = (
        await client.post(
            "/api/allergens/",
            headers=admin_headers,
            json={"name": "Service allergen"},
        )
    ).json()
    ingredient = (
        await client.post(
            "/api/ingredients/",
            json={"name": "Service ingredient"},
        )
    ).json()
    created = await client.post(
        "/api/recipes/",
        headers=author_headers,
        json=recipe_payload(
            cuisine_id=cuisine["id"],
            allergen_ids=[allergen["id"]],
            ingredients=[
                {
                    "ingredient_id": ingredient["id"],
                    "quantity": 150,
                    "measurement": 1,
                }
            ],
        ),
    )
    assert created.status_code == 201
    recipe_id = created.json()["id"]

    selected = await client.get(
        f"/api/ingredients/{ingredient['id']}/recipes",
        params={
            "include": "cuisine, author, allergens, ingredients",
            "select": "id,title",
        },
    )
    assert selected.status_code == 200
    assert selected.json() == [{"id": recipe_id, "title": "Test pasta"}]

    expanded = await client.get(
        f"/api/ingredients/{ingredient['id']}/recipes",
        params={"include": "cuisine,author,allergens,ingredients"},
    )
    assert expanded.status_code == 200
    assert expanded.json()[0]["cuisine"] == cuisine
    assert expanded.json()[0]["allergens"] == [allergen]
    assert expanded.json()[0]["ingredients"][0]["id"] == ingredient["id"]
    assert expanded.json()[0]["author"]["id"]

    default_fields = await client.get(
        f"/api/ingredients/{ingredient['id']}/recipes",
    )
    assert default_fields.status_code == 200
    assert default_fields.json()[0] == {
        "id": recipe_id,
        "title": "Test pasta",
        "difficulty": 2,
        "description": "Pasta with sauce",
        "cooking_time": 25,
    }

    no_results_ingredient = (
        await client.post(
            "/api/ingredients/",
            json={"name": "Unused ingredient"},
        )
    ).json()
    no_results = await client.get(
        f"/api/ingredients/{no_results_ingredient['id']}/recipes",
    )
    assert no_results.status_code == 200
    assert no_results.json() == []

    missing_ingredient = await client.get("/api/ingredients/9999/recipes")
    assert missing_ingredient.status_code == 404


@pytest.mark.asyncio
async def test_recipe_response_helpers_cover_related_and_empty_data(
    client: AsyncClient,
) -> None:
    _, author_headers = await create_account(
        client, "response-helper-author@example.com"
    )
    _, admin_headers = await create_account(
        client,
        "response-helper-admin@example.com",
        is_superuser=True,
    )
    cuisine = (
        await client.post(
            "/api/cuisines/",
            headers=admin_headers,
            json={"name": "Response cuisine"},
        )
    ).json()
    allergen = (
        await client.post(
            "/api/allergens/",
            headers=admin_headers,
            json={"name": "Response allergen"},
        )
    ).json()
    ingredient = (
        await client.post(
            "/api/ingredients/",
            json={"name": "Response ingredient"},
        )
    ).json()
    full_recipe = await client.post(
        "/api/recipes/",
        headers=author_headers,
        json=recipe_payload(
            cuisine_id=cuisine["id"],
            allergen_ids=[allergen["id"]],
            ingredients=[
                {
                    "ingredient_id": ingredient["id"],
                    "quantity": 100,
                    "measurement": 1,
                }
            ],
        ),
    )
    empty_recipe = await client.post(
        "/api/recipes/",
        headers=author_headers,
        json=recipe_payload(title="Plain pasta"),
    )
    assert full_recipe.status_code == 201
    assert empty_recipe.status_code == 201

    async with db_helper.session_factory() as session:
        recipe_with_relations = await session.scalar(
            select(Recipe).where(Recipe.id == full_recipe.json()["id"])
        )
        recipe_without_relations = await session.scalar(
            select(Recipe).where(Recipe.id == empty_recipe.json()["id"])
        )
        assert recipe_with_relations is not None
        assert recipe_without_relations is not None

        complete = await build_recipe_response(recipe_with_relations, session)
        selective = await build_recipe_response_selective(
            recipe_with_relations,
            session,
            ["cuisine", "author", "allergens", "ingredients"],
        )
        basic = await build_recipe_response_selective(
            recipe_with_relations,
            session,
            [],
        )
        empty = await build_recipe_response(recipe_without_relations, session)
        selective_empty = await build_recipe_response_selective(
            recipe_without_relations,
            session,
            ["cuisine", "author", "allergens", "ingredients"],
        )

        assert complete["cuisine"] == cuisine
        assert complete["allergens"] == [allergen]
        assert complete["ingredients"][0]["name"] == "Response ingredient"
        assert selective["author"]["id"] == recipe_with_relations.author_id
        assert set(basic) == {
            "id",
            "title",
            "difficulty",
            "description",
            "cooking_time",
        }
        assert empty["cuisine"] is None
        assert empty["allergens"] == []
        assert empty["ingredients"] == []
        assert selective_empty["cuisine"] is None
        assert selective_empty["allergens"] == []
        assert selective_empty["ingredients"] == []

        orphaned_author_recipe = Recipe(
            id=999999,
            title="Orphaned author",
            description="Recipe whose author is absent",
            cooking_time=10,
            difficulty=1,
            cuisine_id=None,
            author_id=999999,
        )
        orphan_response = await build_recipe_response(
            orphaned_author_recipe,
            session,
        )
        orphan_selective = await build_recipe_response_selective(
            orphaned_author_recipe,
            session,
            ["author"],
        )
        assert orphan_response["author"]["id"] == 0
        assert orphan_selective["author"]["id"] == 0
