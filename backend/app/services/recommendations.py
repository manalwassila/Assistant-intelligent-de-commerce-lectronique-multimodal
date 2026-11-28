import re
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Product

CATEGORY_ALIASES = {
    "laptop": "Laptops", "laptops": "Laptops", "computer": "Laptops", "computers": "Laptops",
    "smartphone": "Smartphones", "smartphones": "Smartphones", "phone": "Smartphones", "phones": "Smartphones", "mobile": "Smartphones", "iphone": "Smartphones", "galaxy": "Smartphones", "pixel": "Smartphones", "redmi": "Smartphones",
    "headphone": "Headphones", "headphones": "Headphones", "earbuds": "Headphones", "earphones": "Headphones",
    "smartwatch": "Smartwatches", "smartwatches": "Smartwatches", "watch": "Smartwatches", "watches": "Smartwatches",
    "tablet": "Tablets", "tablets": "Tablets", "ipad": "Tablets", "accessory": "Accessories", "accessories": "Accessories", "charger": "Accessories", "mouse": "Accessories",
}
OUT_OF_SCOPE_ITEMS = (
    "dress", "dresses", "clothes", "clothing", "apparel", "shirt", "shirts", "pants", "trousers",
    "skirt", "skirts", "shoes", "sneakers", "boots", "food", "groceries", "furniture", "sofa",
    "table", "chair", "makeup", "cosmetics", "perfume", "flowers", "book", "books", "toy", "toys",
)
STOP_WORDS = {"a", "an", "and", "for", "i", "in", "is", "me", "my", "need", "of", "please", "the", "to", "with", "want", "under", "below", "less", "than", "mad", "dh", "good", "best", "looking"}
COLOR_ALIASES = {
    "burgundy": ("burgundy", "burgandy", "burgendy", "maroon", "bordeaux", "wine"),
    "red": ("red", "rouge"),
    "black": ("black", "noir"),
    "white": ("white", "blanc"),
    "blue": ("blue", "bleu"),
    "green": ("green", "vert"),
    "pink": ("pink", "rose"),
    "purple": ("purple", "violet"),
    "silver": ("silver", "argent"),
    "gold": ("gold",),
}


@dataclass
class ShoppingCriteria:
    category: str | None = None
    max_price: Decimal | None = None
    brand: str | None = None
    min_ram_gb: int | None = None
    min_camera_mp: int | None = None
    min_battery_mah: int | None = None
    requested_color: str | None = None
    out_of_scope: bool = False
    requested_item: str | None = None
    feature_terms: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)

    def public_requirements(self) -> list[str]:
        items: list[str] = []
        if self.min_ram_gb:
            items.append(f"At least {self.min_ram_gb} GB RAM")
        if self.min_camera_mp:
            items.append(f"At least {self.min_camera_mp} MP camera")
        if self.min_battery_mah:
            items.append(f"At least {self.min_battery_mah} mAh battery")
        if self.requested_color:
            items.append(f"{self.requested_color.title()} color")
        items.extend(self.feature_terms)
        return items


def parse_shopping_query(query: str, brands: list[str] | None = None) -> ShoppingCriteria:
    normalized = query.lower()
    criteria = ShoppingCriteria()
    for color, aliases in COLOR_ALIASES.items():
        if any(re.search(rf"\b{re.escape(alias)}\b", normalized) for alias in aliases):
            criteria.requested_color = color
            break
    for alias, category in CATEGORY_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", normalized):
            criteria.category = category
            break

    unsupported = next((item for item in OUT_OF_SCOPE_ITEMS if re.search(rf"\b{re.escape(item)}\b", normalized)), None)
    if unsupported:
        criteria.out_of_scope = True
        criteria.requested_item = unsupported

    budget = re.search(r"(?:under|below|less than|(?<!pro )max(?:imum)?|up to|budget(?: of)?|moins de|only)\s*(?:mad|dh)?\s*([\d][\d\s,.]*)(?!\s*(?:gb|go|ram)\b)", normalized)
    if budget:
        amount = budget.group(1).strip().replace(" ", "").replace(",", "")
        try:
            criteria.max_price = Decimal(amount)
        except Exception:
            pass

    ram = re.search(r"(?:at least|min(?:imum)?\s*)?(\d+)\s*gb\s*(?:of\s*)?ram", normalized)
    if ram:
        criteria.min_ram_gb = int(ram.group(1))
    camera = re.search(r"(?:at least|min(?:imum)?\s*)?(\d+)\s*mp(?:\s*camera)?", normalized)
    if camera:
        criteria.min_camera_mp = int(camera.group(1))
    battery = re.search(r"(?:at least|min(?:imum)?\s*)?(\d{4,5})\s*mah", normalized)
    if battery:
        criteria.min_battery_mah = int(battery.group(1))

    known_brands = sorted(brands or [], key=len, reverse=True)
    criteria.brand = next((brand for brand in known_brands if re.search(rf"\b{re.escape(brand.lower())}\b", normalized)), None)
    criteria.feature_terms = [
        term for term in ("camera", "battery", "programming", "gaming", "noise cancellation", "anc", "gps", "lightweight", "portable", "oled", "fast charging")
        if term in normalized
    ]
    criteria.keywords = [token for token in re.findall(r"[a-z0-9]+", normalized) if token not in STOP_WORDS and len(token) > 2]
    return criteria


def _spec_number(product: Product, key: str) -> float:
    try:
        return float(product.specifications.get(key, 0))
    except (ValueError, TypeError):
        return 0


def _matches_numeric_requirements(product: Product, criteria: ShoppingCriteria) -> bool:
    return not (
        (criteria.min_ram_gb and _spec_number(product, "ram_gb") < criteria.min_ram_gb)
        or (criteria.min_camera_mp and _spec_number(product, "camera_mp") < criteria.min_camera_mp)
        or (criteria.min_battery_mah and _spec_number(product, "battery_mah") < criteria.min_battery_mah)
    )


def _matches_color(product: Product, requested_color: str | None) -> bool:
    if requested_color is None:
        return True
    colors = product.specifications.get("available_colors", product.specifications.get("colors", []))
    if isinstance(colors, str):
        colors = [colors]
    if not isinstance(colors, list):
        return False
    aliases = COLOR_ALIASES[requested_color]
    normalized = {re.sub(r"[^a-z]", "", str(color).lower()) for color in colors}
    return any(re.sub(r"[^a-z]", "", alias) in normalized for alias in aliases)


def rank_products(db: Session, query: str, limit: int = 6) -> tuple[ShoppingCriteria, list[tuple[Product, int, str, list[str], list[str]]]]:
    brands = list(db.scalars(select(Product.brand).distinct()).all())
    criteria = parse_shopping_query(query, brands)
    statement = select(Product).options(joinedload(Product.category)).where(Product.is_active.is_(True))
    if criteria.out_of_scope:
        return criteria, []
    if criteria.category:
        statement = statement.join(Product.category).where(Product.category.has(name=criteria.category))
    if criteria.max_price is not None:
        statement = statement.where(Product.price <= criteria.max_price)
    if criteria.brand:
        statement = statement.where(Product.brand.ilike(criteria.brand))
    candidates = list(db.scalars(statement).unique().all())
    candidates = [product for product in candidates if product.stock > 0 and _matches_numeric_requirements(product, criteria) and _matches_color(product, criteria.requested_color)]

    scored: list[tuple[Product, int, str, list[str], list[str]]] = []
    for product in candidates:
        searchable = " ".join([product.name, product.brand, product.description, product.category.name, str(product.specifications)]).lower()
        matched = [term for term in criteria.keywords if term in searchable]
        score = 48 + round((product.rating / 5) * 20) + min(len(matched) * 3, 12)
        if criteria.category:
            score += 14
        if criteria.max_price is not None:
            score += 8
        if criteria.brand and product.brand.lower() == criteria.brand.lower():
            score += 8
        if criteria.min_ram_gb and _spec_number(product, "ram_gb") >= criteria.min_ram_gb:
            score += 5
        if criteria.min_camera_mp and _spec_number(product, "camera_mp") >= criteria.min_camera_mp:
            score += 5
        if criteria.min_battery_mah and _spec_number(product, "battery_mah") >= criteria.min_battery_mah:
            score += 5
        score = min(score, 100)

        specs = product.specifications
        feature_matches: list[str] = []
        if "camera" in criteria.feature_terms and specs.get("camera_mp"):
            feature_matches.append(f"{specs['camera_mp']} MP main camera")
        if "battery" in criteria.feature_terms:
            if specs.get("battery_mah"):
                feature_matches.append(f"{specs['battery_mah']} mAh battery")
            elif specs.get("battery_hours"):
                feature_matches.append(f"up to {specs['battery_hours']} hours rated battery life")
            elif specs.get("battery_days"):
                feature_matches.append(f"up to {specs['battery_days']} days rated battery life")
        if "programming" in criteria.feature_terms:
            if specs.get("processor"):
                feature_matches.append(str(specs["processor"]))
            if specs.get("ram_gb"):
                feature_matches.append(f"{specs['ram_gb']} GB RAM")
        if "gaming" in criteria.feature_terms and specs.get("gpu"):
            feature_matches.append(str(specs["gpu"]))
        if any(term in criteria.feature_terms for term in ("noise cancellation", "anc")) and specs.get("noise_cancellation"):
            feature_matches.append(f"{specs['noise_cancellation']} noise cancellation")
        if any(term in criteria.feature_terms for term in ("lightweight", "portable")):
            if specs.get("screen_inches"):
                feature_matches.append(f"{specs['screen_inches']}-inch display")
            elif specs.get("battery_hours"):
                feature_matches.append(f"up to {specs['battery_hours']} hours rated battery life")
        if criteria.min_ram_gb:
            feature_matches.append(f"{specs.get('ram_gb')} GB RAM")
        if criteria.min_battery_mah:
            feature_matches.append(f"{specs.get('battery_mah')} mAh battery")
        if criteria.min_camera_mp:
            feature_matches.append(f"{specs.get('camera_mp')} MP camera")
        if matched and not feature_matches:
            feature_matches.append(f"Matches catalog details: {', '.join(matched[:3])}")
        explanation = ", ".join(feature_matches[:3]) or f"Rated {product.rating:.1f}/5 and matches your {product.category.name.lower()} search."
        advantages = specs.get("advantages", [])
        disadvantages = specs.get("disadvantages", [])
        tradeoffs = [str(item) for item in disadvantages[:2]] if isinstance(disadvantages, list) else []
        scored.append((product, score, explanation, [*criteria.public_requirements()], tradeoffs))

    scored.sort(key=lambda item: (item[1], float(item[0].rating), -float(item[0].price)), reverse=True)
    return criteria, scored[:limit]
