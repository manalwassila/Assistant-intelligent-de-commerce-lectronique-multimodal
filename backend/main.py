from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.products import router as products_router
from app.api.ai import router as ai_router
from app.api.admin_auth import router as admin_auth_router
from app.api.admin_store import router as admin_store_router
from app.api.orders import router as orders_router
from app.core.config import get_settings

settings = get_settings()
app = FastAPI(title="SmartShop AI API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(products_router)
app.include_router(ai_router)
app.include_router(admin_auth_router)
app.include_router(admin_store_router)
app.include_router(orders_router)
