"""Small optional provider adapters for grounded product responses."""

import json
import base64
import re
import secrets
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.core.config import get_settings


class AIProviderError(RuntimeError):
    pass


def _post_json(url: str, body: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    request = Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urlopen(request, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise AIProviderError("AI provider request failed") from error


def _gemini_text(payload: dict[str, Any]) -> str:
    for step in payload.get("steps", []):
        if step.get("type") != "model_output":
            continue
        for item in step.get("content", []):
            if item.get("type") == "text" and item.get("text"):
                return item["text"].strip()
    return str(payload.get("output_text", "")).strip()


def _openai_text(payload: dict[str, Any]) -> str:
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                return content["text"].strip()
    return str(payload.get("output_text", "")).strip()


def _serpapi_json(url: str, api_key: str, image_bytes: bytes | None = None, mime_type: str | None = None) -> dict[str, Any]:
    if image_bytes is None:
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "SmartShopAI/1.0"})
    else:
        boundary = "----SmartShop" + secrets.token_hex(16)
        body = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"api_key\"\r\n\r\n{api_key}\r\n".encode()
            + f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"product-photo\"\r\nContent-Type: {mime_type}\r\n\r\n".encode()
            + image_bytes + b"\r\n"
            + f"--{boundary}--\r\n".encode()
        )
        request = Request("https://serpapi.com/image", data=body, headers={
            "Accept": "application/json",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": "SmartShopAI/1.0",
        }, method="POST")
    try:
        with urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise AIProviderError("SerpApi image search failed") from error
    if not isinstance(payload, dict) or payload.get("error"):
        raise AIProviderError("SerpApi image search failed")
    return payload


def _identify_with_google_lens(
    image_data_url: str,
    allowed_categories: list[str],
    api_key: str,
    catalog_products: list[dict[str, str]] | None = None,
    country: str = "ma",
    language: str = "fr",
) -> dict[str, Any]:
    try:
        header, encoded = image_data_url.split(",", 1)
        mime_type = header.removeprefix("data:").split(";", 1)[0]
        image_bytes = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as error:
        raise AIProviderError("Invalid image payload") from error
    if mime_type not in {"image/jpeg", "image/png", "image/webp"} or len(image_bytes) > 500 * 1024:
        raise AIProviderError("Google Lens requires a supported photo no larger than 500 KB")

    uploaded = _serpapi_json("https://serpapi.com/image", api_key, image_bytes, mime_type)
    image_id = uploaded.get("image_id")
    if not isinstance(image_id, str) or not image_id:
        raise AIProviderError("SerpApi did not return an image reference")
    search_url = "https://serpapi.com/search.json?" + urlencode({
        "engine": "google_lens", "image_id": image_id, "country": country,
        "hl": language, "safe": "active", "api_key": api_key,
    })
    results = _serpapi_json(search_url, api_key)
    matches = [row for row in results.get("visual_matches", []) if isinstance(row, dict) and row.get("title")]
    related = [row for row in results.get("related_content", []) if isinstance(row, dict)]
    search_text = " ".join(str(row.get("title", "")) for row in matches[:12])
    search_text += " " + " ".join(str(row.get("query", "")) for row in related[:8])

    def tokens(value: str) -> set[str]:
        return {token.casefold() for token in re.findall(r"[a-zA-Z0-9]+", value) if len(token) > 1}

    catalog_match = None
    best_score = (0.0, 0, 0)
    # Score each Lens title separately so tokens from unrelated lower-ranked
    # matches cannot combine into a false exact model identification.
    for match in matches[:8]:
        match_tokens = tokens(str(match.get("title", "")))
        result_numbers = {token for token in match_tokens if any(char.isdigit() for char in token)}
        for item in catalog_products or []:
            identity = tokens(f"{item.get('brand', '')} {item.get('name', '')}")
            model_numbers = {token for token in identity if any(char.isdigit() for char in token)}
            if model_numbers and not (model_numbers & result_numbers):
                continue
            overlap = identity & match_tokens
            score = len(overlap) / len(identity) if identity else 0.0
            rank = (score, len(overlap), len(identity))
            if len(overlap) >= 2 and score >= 0.65 and rank > best_score:
                catalog_match, best_score = item, rank

    if catalog_match:
        category = catalog_match.get("category")
        item_type = str(catalog_match.get("name", "electronic product"))
        brand_or_model = f"{catalog_match.get('brand', '')} {catalog_match.get('name', '')}".strip()
    else:
        category, item_type, brand_or_model = None, "electronic product", ""
        folded = search_text.casefold()
        cues = (
            ("Smartphones", ("iphone", "smartphone", "pixel phone", "mobile phone", "galaxy s")),
            ("Tablets", ("ipad", "tablet", "galaxy tab")),
            ("Laptops", ("laptop", "macbook", "notebook computer", "thinkpad")),
            ("Headphones", ("headphones", "earbuds", "airpods", "headset", "galaxy buds")),
            ("Smartwatches", ("smartwatch", "apple watch", "galaxy watch")),
            ("Accessories", ("charger", "power bank", "computer mouse", "external ssd")),
        )
        for candidate, phrases in cues:
            if candidate in allowed_categories and any(phrase in folded for phrase in phrases):
                category = candidate
                item_type = candidate[:-1].lower() if candidate.endswith("s") else candidate.lower()
                break
    if category not in allowed_categories:
        category = None
    examples = [str(row["title"]).strip() for row in matches[:2] if str(row["title"]).strip()]
    visual_details = "Visual matches: " + "; ".join(examples) if examples else "Google Lens returned no named visual matches."
    return {
        "is_electronics": category is not None,
        "category": category,
        "item_type": item_type[:120],
        "visual_details": visual_details[:240],
        "brand_or_model": brand_or_model[:120],
        "provider": "serpapi_lens",
    }


def generate_grounded_text(instructions: str, context: str, request: str) -> tuple[str | None, str]:
    """Generate from only the retrieved product context; return (text, provider)."""
    settings = get_settings()
    provider = settings.active_ai_provider
    if provider is None:
        return None, "fallback"

    if provider == "gemini":
        prompt = f"{instructions}\n\nRETRIEVED CATALOG DATA (authoritative):\n{context}\n\nSHOPPER REQUEST:\n{request}"
        payload = _post_json(
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            {"model": settings.gemini_model, "input": prompt, "store": False},
            {"x-goog-api-key": settings.gemini_api_key or ""},
        )
        text = _gemini_text(payload)
    else:
        payload = _post_json(
            "https://api.openai.com/v1/responses",
            {
                "model": settings.openai_model,
                "store": False,
                "instructions": f"{instructions}\nUse only the supplied retrieved catalog data:\n{context}",
                "input": request,
            },
            {"Authorization": f"Bearer {settings.openai_api_key}"},
        )
        text = _openai_text(payload)

    return (text or None), provider


def identify_electronic_image(
    image_data_url: str,
    allowed_categories: list[str],
    catalog_products: list[dict[str, str]] | None = None,
) -> tuple[dict[str, Any] | None, str]:
    """Identify an uploaded item, constrained to catalog categories and electronics."""
    settings = get_settings()
    provider = settings.active_ai_provider
    if provider is None:
        serpapi_key = getattr(settings, "serpapi_api_key", None)
        if serpapi_key:
            return _identify_with_google_lens(
                image_data_url,
                allowed_categories,
                serpapi_key,
                catalog_products,
                getattr(settings, "online_search_country", "ma"),
                getattr(settings, "online_search_language", "fr"),
            ), "serpapi_lens"
        return None, "fallback"

    mime_type, encoded = image_data_url[5:].split(";base64,", 1)
    prompt = (
        "Inspect the shopper's photo. Only classify a consumer electronics product if one is clearly visible. "
        "Use one category from this exact list when applicable: " + ", ".join(allowed_categories) + ". "
        "Do not call clothing, furniture, food, or other non-electronics an electronic product. "
        "Return only valid JSON with keys: is_electronics (boolean), category (one exact allowed category or null), "
        "item_type (short product type or null), visual_details (short visible attributes or null), "
        "brand_or_model (only if clearly legible, otherwise null). Do not guess a brand or model."
    )
    if provider == "gemini":
        payload = _post_json(
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            {
                "model": settings.gemini_model,
                "input": [
                    {"type": "text", "text": prompt},
                    {"type": "image", "data": encoded, "mime_type": mime_type},
                ],
                "store": False,
            },
            {"x-goog-api-key": settings.gemini_api_key or ""},
        )
        text = _gemini_text(payload)
    else:
        payload = _post_json(
            "https://api.openai.com/v1/responses",
            {
                "model": settings.openai_model,
                "store": False,
                "input": [{
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {"type": "input_image", "image_url": image_data_url},
                    ],
                }],
            },
            {"Authorization": f"Bearer {settings.openai_api_key}"},
        )
        text = _openai_text(payload)

    try:
        start, end = text.index("{"), text.rindex("}") + 1
        result = json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError) as error:
        raise AIProviderError("AI provider could not classify the image") from error
    if not isinstance(result, dict):
        raise AIProviderError("AI provider returned an invalid image classification")

    category = result.get("category")
    if category not in allowed_categories:
        category = None
    return ({
        "is_electronics": result.get("is_electronics") is True and category is not None,
        "category": category,
        "item_type": str(result.get("item_type") or "")[:120],
        "visual_details": str(result.get("visual_details") or "")[:240],
        "brand_or_model": str(result.get("brand_or_model") or "")[:120],
        "provider": provider,
    }, provider)
