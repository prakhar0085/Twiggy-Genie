from dataclasses import asdict

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, Db
from app.domain.catalog import suggestions

router = APIRouter(prefix="/api/suggestions", tags=["catalog"])


@router.get("")
async def meal_ideas(request: Request, user: CurrentUser, db: Db) -> dict:
    meal = suggestions.meal_time()
    ideas = await suggestions.suggest(
        db, user.profile, meal, enforce_hours=request.app.state.settings.enforce_open_hours
    )
    return {"meal": meal, "ideas": [asdict(idea) for idea in ideas]}
