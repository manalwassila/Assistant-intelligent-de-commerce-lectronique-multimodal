from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.admin_auth import _check_origin, require_admin
from app.database.session import get_db
from app.models import Category, Order, Product
from app.schemas.product import OrderCreate, OrderRead, OrderUpdate, ProductRead, ProductWrite, StoreOverview
from app.services.order_operations import record_order

router = APIRouter(prefix="/api/admin", tags=["store management"], dependencies=[Depends(require_admin)])
ORDER_OPEN = ("new", "confirmed", "processing", "shipped")


def _product_or_404(db: Session, product_id: int) -> Product:
    product = db.scalar(select(Product).options(selectinload(Product.category)).where(Product.id == product_id))
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


def _apply_product_data(db: Session, product: Product, body: ProductWrite) -> None:
    category = db.get(Category, body.category_id)
    if category is None:
        raise HTTPException(status_code=422, detail="Choose an existing category")
    for key, value in body.model_dump().items():
        setattr(product, key, value)


@router.get("/overview", response_model=StoreOverview)
def store_overview(db: Session = Depends(get_db)):
    active, archived, low_stock = db.execute(select(
        func.count(Product.id).filter(Product.is_active.is_(True)),
        func.count(Product.id).filter(Product.is_active.is_(False)),
        func.count(Product.id).filter(Product.is_active.is_(True), Product.stock <= 3),
    )).one()
    total_orders = db.scalar(select(func.count(Order.id))) or 0
    open_orders = db.scalar(select(func.count(Order.id)).where(Order.status.in_(ORDER_OPEN))) or 0
    delivered_orders = db.scalar(select(func.count(Order.id)).where(Order.status == "delivered")) or 0
    gross_sales = db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.status != "cancelled")) or Decimal("0")
    paid_sales = db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.status != "cancelled", Order.payment_status == "paid")) or Decimal("0")
    return StoreOverview(
        active_products=active, archived_products=archived, low_stock_products=low_stock,
        total_orders=total_orders, open_orders=open_orders, delivered_orders=delivered_orders,
        gross_sales=gross_sales, paid_sales=paid_sales,
    )


@router.get("/products", response_model=list[ProductRead])
def managed_products(
    q: str | None = Query(default=None, max_length=160),
    include_archived: bool = True,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(Product).options(selectinload(Product.category)).order_by(Product.name).limit(limit).offset(offset)
    if not include_archived:
        statement = statement.where(Product.is_active.is_(True))
    if q:
        statement = statement.where(Product.name.ilike(f"%{q.strip()}%") | Product.brand.ilike(f"%{q.strip()}%") | Product.sku.ilike(f"%{q.strip()}%"))
    return list(db.scalars(statement).unique().all())


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(body: ProductWrite, request: Request, db: Session = Depends(get_db)):
    _check_origin(request)
    product = Product(name=body.name.strip(), description=body.description.strip(), category_id=body.category_id, brand=body.brand.strip(), price=body.price, image_url=body.image_url, image_alt=body.image_alt, source_url=body.source_url, rating=body.rating, stock=body.stock, sku=body.sku, is_active=body.is_active, specifications=body.specifications)
    _apply_product_data(db, product, body)
    db.add(product)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="That SKU or brand/product name is already in use") from error
    return _product_or_404(db, product.id)


@router.put("/products/{product_id}", response_model=ProductRead)
def update_product(product_id: int, body: ProductWrite, request: Request, db: Session = Depends(get_db)):
    _check_origin(request)
    product = _product_or_404(db, product_id)
    _apply_product_data(db, product, body)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="That SKU or brand/product name is already in use") from error
    return _product_or_404(db, product_id)


@router.delete("/products/{product_id}", response_model=ProductRead)
def archive_product(product_id: int, request: Request, db: Session = Depends(get_db)):
    _check_origin(request)
    product = _product_or_404(db, product_id)
    product.is_active = False
    db.commit()
    return _product_or_404(db, product_id)


@router.get("/orders", response_model=list[OrderRead])
def managed_orders(
    status_filter: str | None = Query(default=None, alias="status", pattern="^(new|confirmed|processing|shipped|delivered|cancelled)$"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(Order).options(selectinload(Order.items)).order_by(Order.created_at.desc(), Order.id.desc()).limit(limit).offset(offset)
    if status_filter:
        statement = statement.where(Order.status == status_filter)
    return list(db.scalars(statement).unique().all())


@router.post("/orders", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(body: OrderCreate, request: Request, db: Session = Depends(get_db)):
    _check_origin(request)
    try:
        order = record_order(
            db, customer_name=body.customer_name, customer_phone=body.customer_phone,
            customer_email=body.customer_email, shipping_address=body.shipping_address,
            shipping_city=body.shipping_city, items=body.items, shipping_fee=body.shipping_fee,
            payment_method=body.payment_method, status=body.status, payment_status=body.payment_status,
        )
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not record this order") from error
    return order


@router.patch("/orders/{order_id}", response_model=OrderRead)
def update_order(order_id: int, body: OrderUpdate, request: Request, db: Session = Depends(get_db)):
    _check_origin(request)
    order = db.scalar(select(Order).options(selectinload(Order.items)).where(Order.id == order_id).with_for_update())
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    changes = body.model_dump(exclude_unset=True)
    if "shipping_fee" in changes:
        if changes["shipping_fee"] is None:
            raise HTTPException(status_code=422, detail="Delivery fee cannot be empty")
        order.total = order.subtotal + changes["shipping_fee"]
    new_status = changes.get("status", order.status)
    if new_status != order.status and (new_status == "cancelled" or order.status == "cancelled"):
        for line in order.items:
            if line.product_id is None:
                continue
            product = db.scalar(select(Product).where(Product.id == line.product_id).with_for_update())
            if product:
                if new_status == "cancelled":
                    product.stock += line.quantity
                elif order.status == "cancelled":
                    if product.stock < line.quantity:
                        raise HTTPException(status_code=409, detail=f"Not enough stock to reopen {order.order_code}")
                    product.stock -= line.quantity
    for key, value in changes.items():
        setattr(order, key, value.strip() if isinstance(value, str) and key in {"delivery_provider", "tracking_number", "notes"} and value else value)
    db.commit()
    return db.scalar(select(Order).options(selectinload(Order.items)).where(Order.id == order_id))
