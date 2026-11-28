"""Localized seller search through SerpApi, with conservative MAD price extraction."""

import json
import re
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from app.core.config import get_settings


def _currency(price: str) -> str:
    normalized = price.upper().replace(" ", "")
    if any(token in normalized for token in ("MAD", "DHS", "DH", "د.م")):
        return "MAD"
    if "EUR" in normalized or "€" in normalized:
        return "EUR"
    if "GBP" in normalized or "£" in normalized:
        return "GBP"
    if "USD" in normalized or "$" in normalized:
        return "USD"
    return "UNKNOWN"


def _safe_https_url(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    parsed = urlparse(value)
    return value if parsed.scheme == "https" and parsed.netloc else None


_BLOCKED_HOSTS = {"toko.ma", "facebook.com", "instagram.com", "youtube.com", "tiktok.com", "idealo.com", "kimovil.com", "gsmarena.com", "pricerunner.com", "keepa.com"}
_PRICE = re.compile(r"(?<![\w/])(?:(?:MAD|DHS?|DH|د\.م\.?|دراهم)\s*(\d[\d ,.]{2,10}\d|\d{4,6})|(\d[\d ,.]{2,10}\d|\d{4,6})\s*(?:MAD|DHS?|DH|د\.م\.?|دراهم))(?![\w/])", re.I)
_BAD_PRICE_CONTEXT = re.compile(r"livraison|livraison|shipping|delivery|par\s+mois|/\s*mois|monthly|\bmois\b", re.I)
_STORAGE = re.compile(r"\b(64|128|256|512|1024)\s?(?:GB|GO)\b|\b(1|2)\s?TB\b", re.I)
_BRANDS_AND_FAMILIES = {
    "apple", "iphone", "ipad", "macbook", "airpods", "samsung", "galaxy", "google", "pixel", "sony", "bose", "xiaomi", "redmi",
    "oneplus", "motorola", "huawei", "honor", "lenovo", "acer", "asus", "dell", "hp", "jbl", "garmin", "anker", "logitech",
    "playstation", "xbox", "nintendo", "thinkpad", "ideapad", "aspire", "pavilion", "tuf", "rog", "wh", "quietcomfort",
}
_MODEL_VARIANTS = {"pro", "max", "ultra", "plus", "mini", "fold", "flip", "neo", "air", "se", "fe", "edge"}
_NON_IDENTITY = {
    "i", "im", "m", "am", "my", "you", "can", "could", "please", "looking", "for", "want", "need", "find", "show", "me", "tell", "recommend", "suggest", "the", "a", "an", "with", "in", "and", "or", "about", "under", "below", "less", "than", "within", "budget", "maximum", "max", "around", "color", "colour",
    "new", "latest", "best", "cheap", "cheapest", "price", "prices", "compare", "comparison", "morocco", "maroc", "ma", "mad", "dhs", "dh",
    "phone", "phones", "smartphone", "smartphones", "laptop", "laptops", "computer", "tablet", "headphones", "earbuds", "watch", "camera",
    "black", "white", "red", "blue", "green", "pink", "purple", "silver", "gold", "burgundy", "burgandy", "burgendy", "maroon", "bordeaux", "wine",
}


def _requested_identity(query: str) -> set[str]:
    cleaned = re.sub(r"\b\d{2,6}\s?(?:MAD|DHS?|DH)\b|\b(?:MAD|DHS?|DH)\s?\d{2,6}\b", " ", query, flags=re.I)
    cleaned = _STORAGE.sub(" ", cleaned)
    tokens = [token.casefold() for token in re.findall(r"[a-zA-Z0-9]+", cleaned)]
    identity = {token for token in tokens if token in _BRANDS_AND_FAMILIES or any(char.isdigit() for char in token)}
    if identity:
        identity.update(token for token in tokens if token in _MODEL_VARIANTS)
    return identity


def _requested_color(query: str) -> set[str]:
    aliases = {
        "burgundy": ("burgundy", "burgandy", "burgendy", "maroon", "bordeaux", "wine"),
        "red": ("red",), "black": ("black",), "white": ("white",), "blue": ("blue",),
        "green": ("green",), "pink": ("pink",), "purple": ("purple",), "silver": ("silver",), "gold": ("gold",),
    }
    folded = query.casefold()
    for values in aliases.values():
        if any(re.search(rf"\b{re.escape(value)}\b", folded) for value in values):
            return set(values)
    return set()


def _variant_matches(query: str, title: str, details: str = "") -> bool:
    haystack = f"{title} {details}".casefold()
    identity = _requested_identity(query)
    if identity and not all(token in haystack for token in identity):
        return False
    colors = _requested_color(query)
    if colors and not any(re.search(rf"\b{re.escape(color)}\b", haystack) for color in colors):
        return False
    requested_storage = _STORAGE.search(query)
    if requested_storage:
        expected = _canonical_storage(requested_storage.group())
        available = _STORAGE.search(haystack)
        actual = _canonical_storage(available.group()) if available else ""
        if expected != actual:
            return False
    return True


def _canonical_storage(value: str) -> str:
    normalized = re.sub(r"\s", "", value).replace("GO", "GB").upper()
    if normalized in {"1024GB", "1TB"}:
        return "1TB"
    if normalized == "2TB":
        return "2TB"
    return normalized


def _parse_mad_price(text: str) -> tuple[str, float] | None:
    for match in _PRICE.finditer(text):
        start, end = match.span()
        if _BAD_PRICE_CONTEXT.search(text[max(0, start - 35):min(len(text), end + 35)]):
            continue
        raw = match.group(0).strip()
        number = (match.group(1) or match.group(2)).replace(" ", "").replace("\u00a0", "")
        if "," in number and len(number.rsplit(",", 1)[1]) == 3:
            number = number.replace(",", "")
        elif "," in number and "." in number:
            number = number.replace(".", "").replace(",", ".")
        elif "," in number:
            number = number.replace(",", ".")
        else:
            number = number.replace(".", "")
        try:
            value = float(number)
        except ValueError:
            continue
        if value >= 100:
            return raw[:100], value
    return None


def _extract_results(payload: dict[str, Any], query: str) -> list[dict[str, Any]]:
    rows = payload.get("shopping_results") or payload.get("inline_shopping_results") or []
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        price = str(row.get("price") or "").strip()
        link = _safe_https_url(row.get("link") or row.get("product_link"))
        details = " ".join(str(row.get(key) or "") for key in ("snippet", "description", "extensions"))
        host = urlparse(link).hostname.lower().removeprefix("www.") if link else ""
        if not title or not price or not link or any(host == bad or host.endswith("." + bad) for bad in _BLOCKED_HOSTS) or not _variant_matches(query, title, details):
            continue
        currency = _currency(price)
        if currency != "MAD":
            continue
        parsed_price = _parse_mad_price(price)
        if not parsed_price:
            continue
        source = str(row.get("source") or "Seller").strip()[:100]
        key = (title.lower(), source.lower(), price.lower())
        if key in seen:
            continue
        seen.add(key)
        # Prefer the number in the displayed MAD price. SerpApi's normalized
        # number can refer to a converted currency or a different variant.
        numeric = parsed_price[1]
        results.append({
            "title": title[:240],
            "source": source,
            "price": price[:100],
            "currency": currency,
            "extracted_price": numeric,
            "link": link,
            "thumbnail": _safe_https_url(row.get("thumbnail")),
            "delivery": str(row.get("delivery") or "")[:180] or None,
            "rating": row.get("rating") if isinstance(row.get("rating"), (int, float)) else None,
            "best_price": False,
        })

    if not rows:
        for row in payload.get("organic_results") or []:
            if not isinstance(row, dict):
                continue
            title = str(row.get("title") or "").strip()
            snippet = str(row.get("snippet") or "").strip()
            link = _safe_https_url(row.get("link"))
            host = urlparse(link).hostname.lower().removeprefix("www.") if link else ""
            if not title or not link or any(host == bad or host.endswith("." + bad) for bad in _BLOCKED_HOSTS):
                continue
            if not _variant_matches(query, title, snippet):
                continue
            parsed = _parse_mad_price(f"{title}. {snippet}")
            if not parsed:
                continue
            price, numeric = parsed
            results.append({
                "title": title[:240], "source": host[:100], "price": price,
                "currency": "MAD", "extracted_price": numeric, "link": link,
                "thumbnail": None, "delivery": None, "rating": None, "best_price": False,
            })

    if results and len({item["currency"] for item in results}) == 1 and results[0]["currency"] != "UNKNOWN":
        comparable = [item for item in results if item["extracted_price"] is not None]
        if comparable:
            lowest = min(comparable, key=lambda item: item["extracted_price"])
            lowest["best_price"] = True
            comparable.sort(key=lambda item: item["extracted_price"])
            others = [item for item in results if item["extracted_price"] is None]
            results = comparable + others
    return results[:12]


def search_online_prices(query: str) -> dict[str, Any]:
    """Return current localized seller offers, or a clear non-error status."""
    settings = get_settings()
    api_key = settings.serpapi_api_key
    if not api_key:
        return {"status": "not_configured", "results": [], "searched_at": None}

    parameters = {
        "engine": "google",
        "q": (re.sub(r"\s+", " ", query).strip() + " prix Maroc")[:300],
        "gl": settings.online_search_country,
        "hl": settings.online_search_language,
        "api_key": api_key,
    }
    request = Request(
        "https://serpapi.com/search.json?" + urlencode(parameters),
        headers={"Accept": "application/json", "User-Agent": "SmartShopAI/1.0"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        return {"status": "unavailable", "results": [], "searched_at": None}

    if not isinstance(payload, dict) or payload.get("error"):
        return {"status": "unavailable", "results": [], "searched_at": None}
    results = _extract_results(payload, query)
    status = "available" if results else "no_results"
    return {
        "status": status,
        "results": results,
        "searched_at": datetime.now(timezone.utc).isoformat() if results else None,
    }
