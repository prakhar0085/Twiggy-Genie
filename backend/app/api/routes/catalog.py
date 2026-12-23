from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import CurrentUser, Db
from app.domain.catalog import service
from app.schemas.catalog import Menu, SearchFilters, SearchResult

router = APIRouter(prefix="/api/restaurants", tags=["catalog"])


@router.get("")
async def search_restaurants(
    filters: Annotated[SearchFilters, Query()], request: Request, user: CurrentUser, db: Db
) -> SearchResult:
    enforce = request.app.state.settings.enforce_open_hours
    return await service.search(db, user.profile, filters, enforce_hours=enforce)


@router.get("/{restaurant_id}/menu")
async def restaurant_menu(restaurant_id: str, request: Request, user: CurrentUser, db: Db) -> Menu:
    enforce = request.app.state.settings.enforce_open_hours
    return await service.menu(db, user.profile, restaurant_id, enforce_hours=enforce)
