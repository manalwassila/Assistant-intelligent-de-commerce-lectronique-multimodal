import json
import re
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session
from langchain_core.runnables import RunnableLambda

from app.ai.provider import AIProviderError, generate_grounded_text, identify_electronic_image
from app.models import Product
from app.schemas.product import CriteriaRead
from app.services.online_shopping import search_online_prices
from app.services.recommendations import ShoppingCriteria, rank_products

GROUNDING_RULES = (
    "You are SmartShop AI, a concise shopping assistant. Use only the supplied catalog records. "
    "Never invent or infer product names, prices, stock, ratings, or specifications. If the records do not answer a question, say what is missing. "
    "Do not imply a product is in stock unless its supplied stock is above zero. Explain recommendations by citing supplied facts."
)
GREETING_ONLY = re.compile(
    r"^(?:hi|hello|hey|good morning|good afternoon|good evening|bonjour|salut|coucou|salam|salaam|assalamu alaikum)"
    r"(?:\s+(?:there|smartshop|assistant))*[.!?, ]*$",
    re.IGNORECASE,
)


def _is_greeting_only(message: str) -> bool:
    return bool(GREETING_ONLY.fullmatch(message.strip()))


def _product_context(products: list[Product]) -> str:
    records: list[dict[str, Any]] = []
    for product in products:
        records.append({
            "name": product.name,
            "brand": product.brand,
            "category": product.category.name,
            "price_mad": str(product.price),
            "rating_out_of_5": product.rating,
            "stock": product.stock,
            "description": product.description,
            "specifications": product.specifications,
        })
    return json.dumps(records, ensure_ascii=False)


def _criteria_read(criteria: ShoppingCriteria) -> CriteriaRead:
    return CriteriaRead(
        category=criteria.category,
        max_price=criteria.max_price,
        brand=criteria.brand,
        requirements=criteria.public_requirements(),
        out_of_scope=criteria.out_of_scope,
        requested_item=criteria.requested_item,
    )


def _fallback_chat(message: str, criteria: ShoppingCriteria, recommendations: list[tuple[Product, int, str, list[str], list[str]]]) -> str:
    if criteria.out_of_scope:
        item = criteria.requested_item or "that item"
        return f"SmartShop currently covers electronics only, so I can’t recommend {item}. I can help you find a phone, laptop, tablet, headphones, smartwatch, or accessory."
    if not recommendations:
        summary = []
        if criteria.category:
            summary.append(criteria.category.lower())
        if criteria.max_price:
            summary.append(f"up to {criteria.max_price:,.0f} MAD")
        if criteria.public_requirements():
            summary.extend(criteria.public_requirements())
        target = ", ".join(summary) or message.strip()
        return f"I couldn't find an in-stock catalog item matching {target}. Try raising the budget or relaxing one requirement."
    names = ", ".join(product.name for product, *_ in recommendations[:3])
    facts = "; ".join(f"{product.name} is {product.price:,.0f} MAD with a {product.rating:.1f}/5 rating" for product, *_ in recommendations[:3])
    return f"I found {len(recommendations)} in-stock option(s) from the catalog. {facts}. The closest matches are {names}. The scores and details below are calculated from catalog data."


def recommend(db: Session, query: str, limit: int = 6) -> tuple[ShoppingCriteria, list[tuple[Product, int, str, list[str], list[str]]]]:
    return rank_products(db, query, limit=limit)


def _understand_and_retrieve(payload: dict[str, Any]) -> dict[str, Any]:
    user_context = [item.get("content", "") for item in payload["history"] if item.get("role") == "user"][-5:]
    if not payload.get("image_data_url") and _is_greeting_only(payload["message"]):
        return {
            **payload,
            "user_context": user_context,
            "criteria": ShoppingCriteria(),
            "recommendations": [],
            "image_analysis": None,
            "image_error": None,
            "online_search": {"status": "skipped", "results": [], "searched_at": None},
            "greeting_only": True,
        }
    image_analysis = None
    image_error = None
    query = payload["message"]
    if user_context and re.match(r"\s*(what about|how about|which one|which is|and\b|same\b|it\b|that\b|this\b|what if)\b", query, re.IGNORECASE):
        query = f"{user_context[-1]} {query}"
    if payload.get("image_data_url"):
        categories = sorted({product.category.name for product in payload["db"].query(Product).filter(Product.is_active.is_(True)).all()})
        try:
            catalog_products = [
                {"name": product.name, "brand": product.brand, "category": product.category.name}
                for product in payload["db"].query(Product).filter(Product.is_active.is_(True)).all()
            ]
            image_analysis, provider = identify_electronic_image(payload["image_data_url"], categories, catalog_products)
            if image_analysis is None:
                image_error = "Photo matching is not configured. Add SERPAPI_API_KEY or a Gemini/OpenAI vision API key to the backend .env, then restart FastAPI."
            elif not image_analysis["is_electronics"]:
                image_error = "I couldn’t identify an electronics product in that photo. Try a clearer photo of a phone, laptop, tablet, headphones, smartwatch, or accessory."
            else:
                image_analysis["provider"] = provider
                match_name = image_analysis["brand_or_model"] or ""
                photo_query = match_name or f"{image_analysis['category']} {image_analysis['item_type']}"
                query = " ".join([
                    photo_query, payload["message"],
                ])
        except AIProviderError:
            image_error = "Photo matching could not reach the visual search provider. Check the SerpApi key and search allowance, then try again."

    if image_error and payload.get("image_data_url"):
        criteria, recommendations = ShoppingCriteria(), []
    else:
        criteria, recommendations = recommend(payload["db"], query, payload["limit"])
    online_search = {"status": "skipped", "results": [], "searched_at": None}
    if criteria.category and not criteria.out_of_scope and not image_error:
        online_search = search_online_prices(query)
    return {
        **payload,
        "user_context": user_context,
        "criteria": criteria,
        "recommendations": recommendations,
        "image_analysis": image_analysis,
        "image_error": image_error,
        "online_search": online_search,
    }


def _grounded_response(state: dict[str, Any]) -> dict[str, Any]:
    message = state["message"]
    user_context = state["user_context"]
    criteria = state["criteria"]
    recommendations = state["recommendations"]
    if state.get("greeting_only"):
        return {
            "answer": "Hi! I’m SmartShop’s electronics shopping assistant. Tell me what device you’re looking for, your budget, or share a product photo, and I’ll help you find a match.",
            "mode": "greeting",
            "products": [],
            "criteria": _criteria_read(criteria),
            "online_search_status": "skipped",
            "online_searched_at": None,
            "online_results": [],
        }
    answer = _fallback_chat(message, criteria, recommendations)
    mode = "fallback"
    if state.get("image_error"):
        answer = state["image_error"]
    elif state.get("image_analysis") and recommendations:
        photo = state["image_analysis"]
        similar = ", ".join(product.name for product, *_ in recommendations[:3])
        if photo.get("provider") == "serpapi_lens":
            detail_text = f" {photo['visual_details']}" if photo.get("visual_details") else ""
            answer = f"Google Lens matched the photo to {photo['item_type'] or 'an electronic product'} ({photo['category']}).{detail_text} Similar catalog options are {similar}. Their catalog details and differences are shown below."
            mode = "serpapi_lens"
        else:
            visible = photo["visual_details"]
            detail_text = f" Visible clues: {visible}." if visible else ""
            answer = f"The photo appears to show {photo['item_type'] or 'an electronic product'} ({photo['category']}).{detail_text} Similar catalog options are {similar}. Their catalog details and differences are shown below."

    online = state["online_search"]
    if online["status"] == "available":
        comparable = next((item for item in online["results"] if item["best_price"]), None)
        if comparable:
            answer += f" Online comparison found {len(online['results'])} seller listings; the lowest comparable price shown is {comparable['price']} from {comparable['source']}."
        else:
            answer += f" Online comparison found {len(online['results'])} seller listings; prices are shown as each seller lists them."
    elif online["status"] == "not_configured":
        answer += " Live seller price comparison is not configured yet. Add SERPAPI_API_KEY to the backend .env file to enable it."
    elif online["status"] == "unavailable":
        answer += " Live seller price search is temporarily unavailable; catalog results are shown below."
    elif online["status"] == "no_results":
        answer += " I couldn’t find online seller listings for this exact search."

    if recommendations and not state.get("image_error"):
        products = [product for product, *_ in recommendations]
        photo_context = state.get("image_analysis")
        request = f"Conversation context from the shopper: {user_context}\nCurrent question: {message}\n"
        context = _product_context(products)
        if online["results"]:
            context = json.dumps({
                "local_catalog": json.loads(_product_context(products)),
                "online_seller_listings": online["results"],
            }, ensure_ascii=False)
            request += "Compare the live seller prices exactly as displayed, name sellers, and keep them separate from local demo catalog prices.\n"
        if photo_context:
            request += f"Photo identification (visual clues only): {photo_context}\n"
            request += "Briefly explain similarities to the supplied catalog products using catalog facts only. "
        else:
            request += "Recommend up to three of the supplied products and briefly explain each match."
        try:
            generated, provider = generate_grounded_text(GROUNDING_RULES, context, request)
            if generated:
                answer, mode = generated, provider
        except AIProviderError:
            pass

    return {
        "answer": answer,
        "mode": mode,
        "products": [
            {"product": product, "relevance_score": score, "explanation": explanation, "matched_requirements": matches, "tradeoffs": tradeoffs}
            for product, score, explanation, matches, tradeoffs in recommendations
        ],
        "criteria": _criteria_read(criteria),
        "online_search_status": online["status"],
        "online_searched_at": online["searched_at"],
        "online_results": online["results"],
    }


# One small chain keeps query understanding/retrieval ahead of grounded generation.
shopping_agent = RunnableLambda(_understand_and_retrieve) | RunnableLambda(_grounded_response)


def answer_chat(
    db: Session,
    message: str,
    history: list[dict[str, str]] | None = None,
    limit: int = 6,
    image_data_url: str | None = None,
) -> dict[str, Any]:
    return shopping_agent.invoke({"db": db, "message": message, "history": history or [], "limit": limit, "image_data_url": image_data_url})


def compare_products(db: Session, products: list[Product]) -> tuple[list[dict[str, Any]], str, str]:
    comparisons: list[dict[str, Any]] = []
    for product in products:
        specs = product.specifications
        advantages = specs.get("advantages", [])
        disadvantages = specs.get("disadvantages", [])
        comparisons.append({
            "product": product,
            "advantages": [str(item) for item in advantages] if isinstance(advantages, list) else [],
            "disadvantages": [str(item) for item in disadvantages] if isinstance(disadvantages, list) else [],
        })

    context = _product_context(products)
    prompt = "Compare these selected products using only the catalog facts. Mention differences in price and relevant specifications. Keep it to 3 sentences."
    summary = " ".join(
        f"{product.name} is {product.price:,.0f} MAD and rated {product.rating:.1f}/5."
        for product in products
    )
    mode = "fallback"
    try:
        generated, provider = generate_grounded_text(GROUNDING_RULES, context, prompt)
        if generated:
            summary, mode = generated, provider
    except AIProviderError:
        pass
    return comparisons, summary, mode
