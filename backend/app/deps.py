from fastapi import Request

from .db import db
from .errors import account_suspended, forbidden, onboarding_incomplete, unauthorized
from .models import AccountStatus, OnboardingStatus, Role, User
from .security import ACCESS_COOKIE, decode_token
import jwt


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _extract_token(request: Request) -> str | None:
    token = request.cookies.get(ACCESS_COOKIE)
    if token:
        return token
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header[7:]
    return None


async def get_current_user(request: Request) -> User:
    token = _extract_token(request)
    if not token:
        raise unauthorized("You are not signed in.")
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise unauthorized()
    except jwt.InvalidTokenError:
        raise unauthorized("Invalid session. Please log in again.")
    if payload.get("type") != "access":
        raise unauthorized("Invalid session. Please log in again.")

    doc = await db.users.find_one({"_id": payload.get("sub")})
    if not doc:
        raise unauthorized("Invalid session. Please log in again.")
    user = User.from_mongo(doc)
    if payload.get("tv") != user.token_version:
        raise unauthorized("Your session is no longer valid. Please log in again.")
    return user


async def get_active_user(request: Request) -> User:
    user = await get_current_user(request)
    if user.status != AccountStatus.ACTIVE.value:
        raise account_suspended()
    return user


async def get_onboarded_user(request: Request) -> User:
    user = await get_active_user(request)
    if user.onboarding_status != OnboardingStatus.COMPLETED.value:
        raise onboarding_incomplete()
    return user


async def get_admin_user(request: Request) -> User:
    user = await get_active_user(request)
    if user.role != Role.ADMIN.value:
        raise forbidden()
    return user
