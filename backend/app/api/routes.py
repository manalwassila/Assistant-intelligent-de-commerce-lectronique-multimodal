from fastapi import APIRouter
from sqlalchemy import text

from app.database.session import engine

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    """Report API and database availability."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
