from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.agent import answer_chat, compare_products, recommend
from app.database.session import get_db
from app.schemas.product import ChatRequest, ChatResponse, CompareRequest, CompareResponse, RecommendRequest
from app.services.catalog import get_products_by_ids

router = APIRouter(prefix="/api/ai")


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    return answer_chat(db, request.message, request.history, image_data_url=request.image_data_url)


@router.post("/recommend", response_model=ChatResponse)
def recommendations(request: RecommendRequest, db: Session = Depends(get_db)):
    return answer_chat(db, request.query, limit=request.limit)


@router.post("/compare", response_model=CompareResponse)
def compare(request: CompareRequest, db: Session = Depends(get_db)):
    if len(set(request.product_ids)) != len(request.product_ids):
        raise HTTPException(status_code=422, detail="Select two or three different products")
    products = get_products_by_ids(db, request.product_ids)
    if len(products) != len(request.product_ids):
        raise HTTPException(status_code=404, detail="One or more selected products were not found")
    comparisons, summary, mode = compare_products(db, products)
    return {"products": comparisons, "summary": summary, "mode": mode}
