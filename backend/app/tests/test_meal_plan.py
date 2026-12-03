import json
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from api.meal_plans import router as meal_plan_router
from authentication.fastapi_users import current_active_verified_user
from schemas.meal_plan import Meal, MealPlanRequest
from services.meal_plan_service import (
    _build_prompt,
    generate_meal_plan,
    parse_generated_meals,
)


def make_request(**overrides):
    values = {
        "cuisine": "Итальянская",
        "allergens": ["арахис"],
        "comment": "Больше овощей",
        "days": 1,
        "include_breakfast": True,
        "include_lunch": True,
        "include_dinner": False,
        "include_snacks": False,
    }
    values.update(overrides)
    return MealPlanRequest(**values)


class MealPlanRequestTests(unittest.TestCase):
    def test_allergens_can_be_omitted(self):
        values = {
            "cuisine": "Итальянская",
            "days": 1,
            "include_breakfast": True,
            "include_lunch": False,
            "include_dinner": False,
            "include_snacks": False,
        }

        request = MealPlanRequest(**values)

        self.assertEqual(request.allergens, [])
        self.assertIn("Аллергены: нет", _build_prompt(request))

    def test_validates_snack_count_only_when_enabled(self):
        request = make_request(include_snacks=True, snacks_per_day=3)
        self.assertEqual(request.snacks_per_day, 3)

        with self.assertRaises(ValueError):
            make_request(include_snacks=True)

        with self.assertRaises(ValueError):
            make_request(snacks_per_day=1)

    def test_requires_at_least_one_meal_and_valid_period(self):
        with self.assertRaises(ValueError):
            make_request(
                include_breakfast=False,
                include_lunch=False,
                include_dinner=False,
            )
        with self.assertRaises(ValueError):
            make_request(days=15)


class MealPlanGenerationTests(unittest.IsolatedAsyncioTestCase):
    def test_parses_expected_meal_array(self):
        request = make_request()
        content = json.dumps(
            [
                {
                    "day_number": 1,
                    "meal_type": "завтрак",
                    "name": "Омлет",
                    "description": "Омлет с овощами",
                },
                {
                    "day_number": 1,
                    "meal_type": "обед",
                    "name": "Ризотто",
                    "description": "Ризотто с грибами",
                },
            ],
            ensure_ascii=False,
        )

        meals = parse_generated_meals(content, request)

        self.assertEqual(len(meals), 2)
        self.assertEqual(meals[0].day_number, 1)

    def test_rejects_missing_selected_meals(self):
        request = make_request()
        content = json.dumps(
            [
                {
                    "day_number": 1,
                    "meal_type": "завтрак",
                    "name": "Омлет",
                    "description": "Омлет с овощами",
                }
            ],
            ensure_ascii=False,
        )

        with self.assertRaises(HTTPException) as error:
            parse_generated_meals(content, request)

        self.assertEqual(error.exception.status_code, 502)

    async def test_sends_request_to_openrouter_and_parses_reply(self):
        request = make_request()
        completion = json.dumps(
            [
                {
                    "day_number": 1,
                    "meal_type": "завтрак",
                    "name": "Омлет",
                    "description": "Омлет с овощами",
                },
                {
                    "day_number": 1,
                    "meal_type": "обед",
                    "name": "Ризотто",
                    "description": "Ризотто с грибами",
                },
            ],
            ensure_ascii=False,
        )

        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {"choices": [{"message": {"content": completion}}]}

        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def post(self, url, headers, json):
                self.url = url
                self.headers = headers
                self.payload = json
                return FakeResponse()

        with patch(
            "services.meal_plan_service.httpx.AsyncClient",
            return_value=FakeClient(),
        ):
            with patch(
                "services.meal_plan_service.settings.openrouter.api_key", "test-key"
            ):
                meals = await generate_meal_plan(request)

        self.assertEqual(len(meals), 2)


class MealPlanEndpointTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(meal_plan_router, prefix="/api")
        self.client = TestClient(self.app)

    def test_requires_verified_user(self):
        response = self.client.post(
            "/api/meal-plans/generate",
            json={
                "cuisine": "Итальянская",
                "days": 1,
                "include_breakfast": True,
                "include_lunch": False,
                "include_dinner": False,
                "include_snacks": False,
            },
        )

        self.assertEqual(response.status_code, 401)

    def test_verified_user_receives_meal_array(self):
        self.app.dependency_overrides[current_active_verified_user] = lambda: object()
        expected_meals = [
            Meal(
                day_number=1,
                meal_type="завтрак",
                name="Омлет",
                description="Омлет с овощами",
            )
        ]
        with patch(
            "api.meal_plans.generate_meal_plan",
            new=AsyncMock(return_value=expected_meals),
        ):
            response = self.client.post(
                "/api/meal-plans/generate",
                json={
                    "cuisine": "Итальянская",
                    "days": 1,
                    "include_breakfast": True,
                    "include_lunch": False,
                    "include_dinner": False,
                    "include_snacks": False,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["meal_type"], "завтрак")
