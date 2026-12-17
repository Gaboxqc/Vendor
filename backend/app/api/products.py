"""Fixing mistakes (task 21): `PATCH /api/products/{id}` corrects a weight, and
`POST /api/products/{id}/matches/{item_id}/reject` marks a match as wrong.

Products and matches are shared, so any seller may fix them, and the fix counts for everyone. A
rejected match is never touched by the search again, so it does not come back."""

import re
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import Engine, update
from sqlalchemy.orm import Session

from app.api import ApiError, get_engine
from app.api.finds import money
from app.models import Match, Product

router = APIRouter()

# Where a weight came from when a seller typed it from the Amazon page.
SELLER = "seller"
WEIGHT_TEXT = re.compile(r"[0-9]{1,3}(\.[0-9]{1,2})?")
MOST_LB = Decimal(200)


class WeightChange(BaseModel):
    """Pounds, as text, from the Amazon page: "1.20"."""

    weight_lb: str


class ProductWeight(BaseModel):
    product_id: int
    weight_lb: str
    weight_source: str


class Rejected(BaseModel):
    product_id: int
    shop_item_id: int
    rejected: bool


@router.patch("/products/{product_id}")
def patch_product(
    product_id: int, change: WeightChange, engine: Annotated[Engine, Depends(get_engine)]
) -> ProductWeight:
    """Correct a product's weight. It replaces any estimate, for every seller."""
    text = change.weight_lb.strip()
    if not WEIGHT_TEXT.fullmatch(text) or not Decimal(0) < Decimal(text) <= MOST_LB:
        raise ApiError(422, "weight_looks_wrong",
                       "The weight must be pounds above 0 and up to 200, like 1.20.")
    weight = Decimal(text)
    with Session(engine) as session:
        product = session.get(Product, product_id, with_for_update=True)
        if product is None:
            raise ApiError(404, "not_found", "There is no such product.")
        product.weight_lb = weight
        product.weight_source = SELLER
        session.commit()
    return ProductWeight(product_id=product_id, weight_lb=money(weight), weight_source=SELLER)


@router.post("/products/{product_id}/matches/{item_id}/reject")
def reject_match(
    product_id: int, item_id: int, engine: Annotated[Engine, Depends(get_engine)]
) -> Rejected:
    """Mark a match as wrong. It stops counting for everyone and never comes back. Rejecting it
    again changes nothing."""
    with Session(engine) as session:
        found = session.execute(
            update(Match)
            .where(Match.product_id == product_id, Match.shop_item_id == item_id)
            .values(rejected=True)
            .returning(Match.id)
        ).first()
        session.commit()
    if found is None:
        raise ApiError(404, "not_found", "There is no such match.")
    return Rejected(product_id=product_id, shop_item_id=item_id, rejected=True)
