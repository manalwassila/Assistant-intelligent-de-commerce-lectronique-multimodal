from collections import defaultdict, deque
from time import time

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.schemas.product import CustomerOrderConfirmation, CustomerOrderCreate
from app.services.order_operations import record_order

router = APIRouter(prefix="/api/orders", tags=["orders"])
_recent_orders: dict[str, deque[float]] = defaultdict(deque)


@router.get("/shipping-fee")
def shipping_fee():
    return {"delivery_fee_mad": get_settings().default_delivery_fee_mad}


@router.post("", response_model=CustomerOrderConfirmation, status_code=status.HTTP_201_CREATED)
def place_order(body: CustomerOrderCreate, request: Request, db: Session = Depends(get_db)):
    address = request.client.host if request.client else "unknown"
    attempts = _recent_orders[address]
    now = time()
    while attempts and now - attempts[0] > 60:
        attempts.popleft()
    if len(attempts) >= 5:
        raise HTTPException(status_code=429, detail="Too many orders from this connection. Please wait and try again.")
    try:
        order = record_order(
            db, customer_name=body.customer_name, customer_phone=body.customer_phone,
            customer_email=body.customer_email, shipping_address=body.shipping_address,
            shipping_city=body.shipping_city, items=body.items,
            shipping_fee=get_settings().default_delivery_fee_mad,
        )
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not place this order") from error
    attempts.append(now)
    return CustomerOrderConfirmation(order_code=order.order_code, total=order.total, status=order.status)
