import base64
import hashlib
import hmac
import json
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.core.config import get_settings
from app.schemas.product import AdminLoginRequest

router = APIRouter(prefix="/api/admin", tags=["store management"])
COOKIE_NAME = "omnishop_admin_session"
SESSION_SECONDS = 8 * 60 * 60
_failed_attempts: dict[str, deque[float]] = defaultdict(deque)


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def _configured_settings():
    settings = get_settings()
    if not settings.admin_email or not settings.admin_password or not settings.admin_session_secret:
        raise HTTPException(status_code=503, detail="Store manager login is not configured")
    return settings


def require_admin(request: Request) -> str:
    settings = _configured_settings()
    token = request.cookies.get(COOKIE_NAME, "")
    try:
        payload_part, signature_part = token.split(".", 1)
        expected = _b64(hmac.new(settings.admin_session_secret.encode(), payload_part.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature_part, expected):
            raise ValueError
        payload = json.loads(base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4)))
        if payload.get("email") != settings.admin_email or int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError
    except (ValueError, TypeError, json.JSONDecodeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Store manager login required")
    return settings.admin_email


def _check_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin not in get_settings().allowed_origins:
        raise HTTPException(status_code=403, detail="Request origin is not allowed")


@router.post("/login")
def login(body: AdminLoginRequest, request: Request, response: Response) -> dict[str, str]:
    settings = _configured_settings()
    _check_origin(request)
    address = request.client.host if request.client else "unknown"
    attempts = _failed_attempts[address]
    now = time.time()
    while attempts and now - attempts[0] > 900:
        attempts.popleft()
    if len(attempts) >= 8:
        raise HTTPException(status_code=429, detail="Too many sign-in attempts. Try again in 15 minutes.")
    correct_email = hmac.compare_digest(body.email.strip().lower(), settings.admin_email.strip().lower())
    correct_password = hmac.compare_digest(body.password, settings.admin_password)
    if not (correct_email and correct_password):
        attempts.append(now)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    attempts.clear()
    payload_part = _b64(json.dumps({"email": settings.admin_email, "exp": int(now + SESSION_SECONDS)}, separators=(",", ":")).encode())
    signature = _b64(hmac.new(settings.admin_session_secret.encode(), payload_part.encode(), hashlib.sha256).digest())
    response.set_cookie(
        COOKIE_NAME,
        f"{payload_part}.{signature}",
        max_age=SESSION_SECONDS,
        httponly=True,
        secure=settings.admin_cookie_secure,
        samesite="strict",
        path="/api/admin",
    )
    return {"email": settings.admin_email, "message": "Signed in"}


@router.post("/logout")
def logout(request: Request, response: Response, _: str = Depends(require_admin)) -> dict[str, str]:
    _check_origin(request)
    response.delete_cookie(COOKIE_NAME, path="/api/admin", secure=get_settings().admin_cookie_secure, httponly=True, samesite="strict")
    return {"message": "Signed out"}


@router.get("/session")
def session(email: str = Depends(require_admin)) -> dict[str, str]:
    return {"email": email}
