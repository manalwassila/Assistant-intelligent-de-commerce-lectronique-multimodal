from decimal import Decimal
from datetime import datetime
import base64
import binascii
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryRead(BaseModel):
    id: int
    name: str
    description: str
    product_count: int = 0
    model_config = ConfigDict(from_attributes=True)


class ProductRead(BaseModel):
    id: int
    name: str
    description: str
    category: CategoryRead
    brand: str
    price: Decimal
    image_url: str
    image_alt: str | None = None
    source_url: str | None = None
    rating: float
    stock: int
    sku: str | None = None
    is_active: bool = True
    is_store_item: bool = False
    specifications: dict[str, Any]
    model_config = ConfigDict(from_attributes=True)


class ProductWrite(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str = Field(min_length=2, max_length=5000)
    category_id: int = Field(gt=0)
    brand: str = Field(min_length=1, max_length=80)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    image_url: str = Field(default="", max_length=500)
    image_alt: str | None = Field(default=None, max_length=240)
    source_url: str | None = Field(default=None, max_length=600)
    rating: float = Field(default=0, ge=0, le=5)
    stock: int = Field(default=0, ge=0, le=1000000)
    sku: str | None = Field(default=None, max_length=64)
    is_active: bool = True
    is_store_item: bool = True
    specifications: dict[str, Any] = Field(default_factory=dict)

    @field_validator("image_url", "source_url")
    @classmethod
    def validate_web_url(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return value
        from urllib.parse import urlparse
        parsed = urlparse(value)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("Product image and source URLs must use HTTPS")
        return value

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str | None) -> str | None:
        normalized = value.strip().upper() if value else None
        return normalized or None


class AdminLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


class OrderItemWrite(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=10000)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=160)
    customer_phone: str = Field(min_length=5, max_length=40)
    customer_email: str | None = Field(default=None, max_length=254)
    shipping_address: str = Field(min_length=4, max_length=2000)
    shipping_city: str = Field(min_length=2, max_length=100)
    shipping_fee: Decimal = Field(default=Decimal("0"), ge=0, max_digits=10, decimal_places=2)
    payment_method: str = Field(default="cash_on_delivery", pattern="^(cash_on_delivery|manual)$")
    status: str = Field(default="new", pattern="^(new|confirmed|processing|shipped|delivered|cancelled)$")
    payment_status: str = Field(default="unpaid", pattern="^(unpaid|paid|refunded)$")
    delivery_provider: str | None = Field(default=None, max_length=100)
    tracking_number: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=4000)
    items: list[OrderItemWrite] = Field(min_length=1, max_length=30)


class CustomerOrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=160)
    customer_phone: str = Field(min_length=5, max_length=40)
    customer_email: str | None = Field(default=None, max_length=254)
    shipping_address: str = Field(min_length=4, max_length=2000)
    shipping_city: str = Field(min_length=2, max_length=100)
    items: list[OrderItemWrite] = Field(min_length=1, max_length=20)


class OrderUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(new|confirmed|processing|shipped|delivered|cancelled)$")
    payment_status: str | None = Field(default=None, pattern="^(unpaid|paid|refunded)$")
    delivery_provider: str | None = Field(default=None, max_length=100)
    tracking_number: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=4000)
    shipping_fee: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)


class OrderItemRead(BaseModel):
    id: int
    product_id: int | None
    product_name: str
    sku: str | None
    unit_price: Decimal
    quantity: int
    line_total: Decimal
    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    id: int
    order_code: str
    customer_name: str
    customer_phone: str
    customer_email: str | None
    shipping_address: str
    shipping_city: str
    subtotal: Decimal
    shipping_fee: Decimal
    total: Decimal
    status: str
    payment_status: str
    payment_method: str
    delivery_provider: str | None
    tracking_number: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]
    model_config = ConfigDict(from_attributes=True)


class CustomerOrderConfirmation(BaseModel):
    order_code: str
    total: Decimal
    status: str


class StoreOverview(BaseModel):
    active_products: int
    archived_products: int
    low_stock_products: int
    total_orders: int
    open_orders: int
    delivered_orders: int
    gross_sales: Decimal
    paid_sales: Decimal


class RecommendationRead(BaseModel):
    product: ProductRead
    relevance_score: int = Field(ge=0, le=100)
    explanation: str
    matched_requirements: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)


class CriteriaRead(BaseModel):
    category: str | None = None
    max_price: Decimal | None = None
    brand: str | None = None
    requirements: list[str] = Field(default_factory=list)
    out_of_scope: bool = False
    requested_item: str | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    history: list[dict[str, str]] = Field(default_factory=list, max_length=20)
    image_data_url: str | None = Field(default=None, max_length=7_000_000)

    @field_validator("image_data_url")
    @classmethod
    def validate_image_data_url(cls, value: str | None) -> str | None:
        if value is None:
            return value
        match = re.fullmatch(r"data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/]+={0,2})", value)
        if not match:
            raise ValueError("Use a JPEG, PNG, or WebP image encoded as a data URL")
        try:
            decoded = base64.b64decode(match.group(2), validate=True)
        except (binascii.Error, ValueError) as error:
            raise ValueError("The image data is invalid") from error
        if len(decoded) > 5 * 1024 * 1024:
            raise ValueError("Images must be 5 MB or smaller")
        mime_type = match.group(1)
        if (
            (mime_type == "image/png" and not decoded.startswith(b"\x89PNG\r\n\x1a\n"))
            or (mime_type == "image/jpeg" and not decoded.startswith(b"\xff\xd8\xff"))
            or (mime_type == "image/webp" and not (decoded.startswith(b"RIFF") and decoded[8:12] == b"WEBP"))
        ):
            raise ValueError("The image contents do not match the selected file type")
        return value


class OnlinePriceRead(BaseModel):
    title: str
    source: str
    price: str
    currency: str
    extracted_price: float | None = None
    link: str
    thumbnail: str | None = None
    delivery: str | None = None
    rating: float | None = None
    best_price: bool = False


class ChatResponse(BaseModel):
    answer: str
    mode: str
    products: list[RecommendationRead]
    criteria: CriteriaRead
    online_search_status: Literal["available", "not_configured", "unavailable", "no_results", "skipped"] = "skipped"
    online_searched_at: str | None = None
    online_results: list[OnlinePriceRead] = Field(default_factory=list)


class RecommendRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    limit: int = Field(default=6, ge=1, le=12)


class CompareRequest(BaseModel):
    product_ids: list[int] = Field(min_length=2, max_length=3)


class CompareProductRead(BaseModel):
    product: ProductRead
    advantages: list[str]
    disadvantages: list[str]


class CompareResponse(BaseModel):
    products: list[CompareProductRead]
    summary: str
    mode: str
