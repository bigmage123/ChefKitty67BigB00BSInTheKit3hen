import json
from collections import Counter
from typing import List

import httpx
from fastapi import HTTPException, status
from pydantic import TypeAdapter, ValidationError

from config import settings
from schemas.meal_plan import Meal, MealPlanRequest


def _selected_meal_types(request: MealPlanRequest) -> Counter:
    selected: List[str] = []
    if request.include_breakfast:
        selected.append("завтрак")
    if request.include_lunch:
        selected.append("обед")
    if request.include_dinner:
        selected.append("ужин")
    if request.include_snacks:
        assert request.snacks_per_day is not None
        selected.extend(["перекус"] * request.snacks_per_day)
    return Counter(selected)


def parse_generated_meals(content: str, request: MealPlanRequest) -> List[Meal]:
    try:
        raw_meals = json.loads(content)
    except json.JSONDecodeError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenRouter returned invalid meal-plan JSON",
        ) from error

    try:
        meals = TypeAdapter(List[Meal]).validate_python(raw_meals)
    except ValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenRouter returned meals in an invalid format",
        ) from error

    expected_types = _selected_meal_types(request)
    if len(meals) != request.days * sum(expected_types.values()):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenRouter returned an unexpected number of meals",
        )

    for day_number in range(1, request.days + 1):
        actual_types = Counter(
            meal.meal_type for meal in meals if meal.day_number == day_number
        )
        if actual_types != expected_types:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="OpenRouter did not return the selected meals for every day",
            )

    return meals


def _build_prompt(request: MealPlanRequest) -> str:
    selected_types = []
    if request.include_breakfast:
        selected_types.append("завтрак")
    if request.include_lunch:
        selected_types.append("обед")
    if request.include_dinner:
        selected_types.append("ужин")
    if request.include_snacks:
        assert request.snacks_per_day is not None
        selected_types.append(
            f'{request.snacks_per_day} перекус(а) в день, тип "перекус"'
        )

    return (
        "Составь разнообразный рацион на указанное число дней. Ответь только валидным "
        "JSON-массивом без Markdown и дополнительного текста. Каждый элемент массива "
        "должен иметь поля: day_number (целое число от 1), meal_type (одно из "
        '"завтрак", "обед", "ужин", "перекус"), name и description. '
        "Названия и описания пиши на русском. Для каждого дня верни каждый выбранный "
        "тип приема пищи ровно нужное число раз, не добавляй другие типы. "
        "Строго исключи перечисленные аллергены из ингредиентов и предложений.\n\n"
        f"Кухня: {request.cuisine}\n"
        f"Количество дней: {request.days}\n"
        f"Приемы пищи: {', '.join(selected_types)}\n"
        f"Аллергены: {', '.join(request.allergens) if request.allergens else 'нет'}\n"
        f"Комментарий: {request.comment or 'нет'}"
    )


async def generate_meal_plan(request: MealPlanRequest) -> List[Meal]:
    openrouter = settings.openrouter
    if not openrouter.api_key.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI meal-plan generation is not configured",
        )

    url = f"{openrouter.base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {openrouter.api_key}"}
    payload = {
        "model": openrouter.model,
        "messages": [
            {
                "role": "system",
                "content": "Ты — профессиональный повар. Строго учитывай список аллергенов и не "
                "используй их в блюде. Ненавязчиво стилизуй описание одного блюда так, будто ты котик",
            },
            {"role": "user", "content": _build_prompt(request)},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=openrouter.timeout_seconds) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="OpenRouter request timed out",
        ) from error
    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OpenRouter request failed with status {error.response.status_code}",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not connect to OpenRouter",
        ) from error

    try:
        provider_result = response.json()
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenRouter returned an invalid response",
        ) from error

    if not isinstance(provider_result, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenRouter returned an invalid response",
        )

    choices = provider_result.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenRouter response did not contain a completion",
        )

    message = choices[0].get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenRouter response did not contain text content",
        )

    return parse_generated_meals(content, request)
