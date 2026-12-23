from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, Db
from app.domain.cart import service
from app.schemas.cart import AddToCart, CartView

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("")
async def view_cart(user: CurrentUser, db: Db) -> CartView:
    return await service.view_cart(db, user)


@router.post("/items")
async def add_to_cart(body: AddToCart, request: Request, user: CurrentUser, db: Db) -> CartView:
    enforce = request.app.state.settings.enforce_open_hours
    return await service.add_to_cart(db, user, body, enforce_hours=enforce)


@router.delete("")
async def clear_cart(user: CurrentUser, db: Db) -> CartView:
    return await service.clear_cart(db, user)
