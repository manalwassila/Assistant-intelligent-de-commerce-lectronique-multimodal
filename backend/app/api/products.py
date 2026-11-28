from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.product import CategoryRead, ProductRead
from app.services.catalog import get_categories, get_product, search_products

router = APIRouter(prefix="/api")


@router.get("/categories", response_model=list[CategoryRead])
def categories(db: Session = Depends(get_db)):
    return get_categories(db)


@router.get("/products/search", response_model=list[ProductRead])
def search(
    q: str = Query(min_length=1, max_length=160),
    category: str | None = Query(default=None, max_length=80),
    brand: str | None = Query(default=None, max_length=80),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    sort_by: str = Query(default="relevance", pattern="^(relevance|price_asc|price_desc|rating|name)$"),
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return search_products(db, q=q, category=category, brand=brand, min_price=min_price, max_price=max_price, sort_by=sort_by, limit=limit, offset=offset)


@router.get("/products", response_model=list[ProductRead])
def list_products(
    q: str | None = Query(default=None, max_length=160),
    category: str | None = Query(default=None, max_length=80),
    brand: str | None = Query(default=None, max_length=80),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    sort_by: str = Query(default="relevance", pattern="^(relevance|price_asc|price_desc|rating|name)$"),
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return search_products(db, q=q, category=category, brand=brand, min_price=min_price, max_price=max_price, sort_by=sort_by, limit=limit, offset=offset)


@router.get("/products/{product_id}", response_model=ProductRead)
def product_details(product_id: int, db: Session = Depends(get_db)):
    product = get_product(db, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
