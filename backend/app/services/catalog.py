from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Category, Product


def search_products(
    db: Session,
    *,
    q: str | None = None,
    category: str | None = None,
    brand: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    sort_by: str = "relevance",
    limit: int = 24,
    offset: int = 0,
) -> list[Product]:
    statement = select(Product).options(joinedload(Product.category))
    statement = statement.where(Product.is_active.is_(True))
    if q:
        term = f"%{q.strip()}%"
        statement = statement.where(
            or_(Product.name.ilike(term), Product.description.ilike(term), Product.brand.ilike(term), cast(Product.specifications, String).ilike(term))
        )
    if category:
        statement = statement.join(Product.category).where(func.lower(Category.name) == category.strip().lower())
    if brand:
        statement = statement.where(Product.brand.ilike(brand.strip()))
    if min_price is not None:
        statement = statement.where(Product.price >= min_price)
    if max_price is not None:
        statement = statement.where(Product.price <= max_price)

    ordering = {
        "price_asc": (Product.price.asc(),),
        "price_desc": (Product.price.desc(),),
        "rating": (Product.rating.desc(), Product.name.asc()),
        "name": (Product.name.asc(),),
    }.get(sort_by, (Product.name.asc(),))
    return list(db.scalars(statement.order_by(*ordering).offset(offset).limit(limit)).unique().all())


def get_product(db: Session, product_id: int) -> Product | None:
    return db.scalar(select(Product).options(joinedload(Product.category)).where(Product.id == product_id, Product.is_active.is_(True)))


def get_categories(db: Session) -> list[dict[str, object]]:
    categories = db.scalars(select(Category).order_by(Category.name)).all()
    return [
        {"id": category.id, "name": category.name, "description": category.description, "product_count": sum(product.is_active for product in category.products)}
        for category in categories
    ]


def get_products_by_ids(db: Session, product_ids: list[int]) -> list[Product]:
    products = db.scalars(
        select(Product).options(joinedload(Product.category)).where(Product.id.in_(product_ids), Product.is_active.is_(True))
    ).unique().all()
    by_id = {product.id: product for product in products}
    return [by_id[product_id] for product_id in product_ids if product_id in by_id]
