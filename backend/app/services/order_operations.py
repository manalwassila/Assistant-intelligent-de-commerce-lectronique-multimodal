from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Order, OrderItem, Product


def record_order(
    db: Session,
    *,
    customer_name: str,
    customer_phone: str,
    customer_email: str | None,
    shipping_address: str,
    shipping_city: str,
    items: list,
    shipping_fee: Decimal = Decimal("0"),
    payment_method: str = "cash_on_delivery",
    status: str = "new",
    payment_status: str = "unpaid",
) -> Order:
    quantities: dict[int, int] = {}
    for item in items:
        quantities[item.product_id] = quantities.get(item.product_id, 0) + item.quantity
    locked_products: dict[int, Product] = {}
    subtotal = Decimal("0")
    for product_id, quantity in quantities.items():
        product = db.scalar(select(Product).where(Product.id == product_id).with_for_update())
        if product is None or not product.is_active or not product.is_store_item:
            raise HTTPException(status_code=422, detail=f"Product {product_id} is not listed for sale")
        if status != "cancelled" and product.stock < quantity:
            raise HTTPException(status_code=409, detail=f"Only {product.stock} unit(s) of {product.name} are in stock")
        locked_products[product_id] = product
        subtotal += product.price * quantity

    order = Order(
        order_code="pending", customer_name=customer_name.strip(), customer_phone=customer_phone.strip(),
        customer_email=customer_email.strip() if customer_email else None,
        shipping_address=shipping_address.strip(), shipping_city=shipping_city.strip(),
        subtotal=subtotal, shipping_fee=shipping_fee, total=subtotal + shipping_fee,
        status=status, payment_status=payment_status, payment_method=payment_method,
    )
    for product_id, quantity in quantities.items():
        product = locked_products[product_id]
        order.items.append(OrderItem(
            product_id=product.id, product_name=product.name, sku=product.sku,
            unit_price=product.price, quantity=quantity, line_total=product.price * quantity,
        ))
        if status != "cancelled":
            product.stock -= quantity
    db.add(order)
    db.flush()
    order.order_code = f"OM-{order.id:06d}"
    db.commit()
    return db.scalar(select(Order).options(selectinload(Order.items)).where(Order.id == order.id))
