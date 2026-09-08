from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response
from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..deps import client_ip, get_current_user
from ..errors import account_suspended, conflict, invalid_request, unauthorized
from ..models import (
    AccountStatus, AuthProvider, ChangePasswordRequest, ForgotPasswordRequest,
    GoogleSessionRequest, LoginRequest, RegisterRequest, ResetPasswordRequest, User,
    new_id, utcnow_iso,
)
from ..security import (
    clear_auth_cookies, create_access_token, create_refresh_token, decode_token,
    generate_token, hash_password, hash_token, rate_limit, set_auth_cookies,
    verify_password, REFRESH_COOKIE,
)
from ..services import audit_service, user_service
import jwt
import requests

router = APIRouter(prefix="/auth", tags=["auth"])

EMERGENT_SESSION_URL = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"


async def _issue_session(user: User, response: Response, ip: str | None = None):
    jti = new_id()
    access = create_access_token(user.id, user.role, user.token_version)
    refresh = create_refresh_token(user.id, jti)
    await db.sessions.insert_one({
        "_id": new_id(),
        "jti": jti,
        "user_id": user.id,
        "created_at": utcnow_iso(),
        "ip": ip,
        "expires_at": datetime.now(timezone.utc) + timedelta(days=config.REFRESH_TOKEN_DAYS),
    })
    set_auth_cookies(response, access, refresh)
    now = utcnow_iso()
    await db.users.update_one({"_id": user.id}, {"$set": {"last_login_at": now, "updated_at": now}})
    user.last_login_at = now
    return access


async def _check_lockout(identifier: str):
    doc = await db.login_attempts.find_one({"identifier": identifier})
    if not doc:
        return
    if doc.get("count", 0) >= config.LOGIN_MAX_ATTEMPTS:
        last = datetime.fromisoformat(doc["last_attempt_at"])
        if datetime.now(timezone.utc) - last < timedelta(minutes=config.LOGIN_LOCKOUT_MINUTES):
            raise conflict("ACCOUNT_LOCKED", "Too many failed attempts. Please try again in a few minutes.")
        await db.login_attempts.delete_one({"identifier": identifier})


async def _register_failure(identifier: str):
    await db.login_attempts.update_one(
        {"identifier": identifier},
        {"$inc": {"count": 1}, "$set": {"last_attempt_at": utcnow_iso()}},
        upsert=True,
    )


@router.post("/register")
async def register(payload: RegisterRequest, request: Request, response: Response):
    ip = client_ip(request)
    rate_limit(f"register:{ip}", limit=10, window_seconds=600)
    email = payload.email.lower().strip()
    user = User(email=email, password_hash=hash_password(payload.password))
    try:
        await db.users.insert_one(user.to_mongo())
    except DuplicateKeyError:
        raise conflict("EMAIL_IN_USE", "An account with this email already exists.")
    await audit_service.record(audit_service.ACCOUNT_CREATED, actor_user_id=user.id,
                               metadata={"provider": "PASSWORD"}, ip=ip)
    await _issue_session(user, response, ip)
    return await user_service.session_view(user)


@router.post("/login")
async def login(payload: LoginRequest, request: Request, response: Response):
    ip = client_ip(request)
    email = payload.email.lower().strip()
    identifier = f"{ip}:{email}"
    rate_limit(f"login:{ip}", limit=30, window_seconds=300)
    await _check_lockout(identifier)

    doc = await db.users.find_one({"email": email})
    if not doc or not verify_password(payload.password, doc.get("password_hash") or ""):
        await _register_failure(identifier)
        raise unauthorized("Incorrect email or password.")

    user = User.from_mongo(doc)
    if user.status != AccountStatus.ACTIVE.value:
        raise account_suspended()

    await db.login_attempts.delete_one({"identifier": identifier})
    await _issue_session(user, response, ip)
    await audit_service.record(audit_service.ACCOUNT_LOGIN, actor_user_id=user.id, ip=ip)
    return await user_service.session_view(user)


@router.post("/google/session")
async def google_session(payload: GoogleSessionRequest, request: Request, response: Response):
    """Exchanges an Emergent Google session_id for an Alexander session."""
    ip = client_ip(request)
    rate_limit(f"google:{ip}", limit=20, window_seconds=300)
    try:
        resp = requests.get(
            EMERGENT_SESSION_URL, headers={"X-Session-ID": payload.session_id}, timeout=20
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        raise unauthorized("Google sign-in could not be verified. Please try again.")

    email = (data.get("email") or "").lower().strip()
    google_id = data.get("id")
    if not email or not google_id:
        raise unauthorized("Google sign-in could not be verified. Please try again.")

    doc = await db.users.find_one({"$or": [{"google_id": google_id}, {"email": email}]})
    if doc:
        user = User.from_mongo(doc)
        if user.status != AccountStatus.ACTIVE.value:
            raise account_suspended()
        updates = {"updated_at": utcnow_iso(), "email_verified": True}
        if not user.google_id:
            updates["google_id"] = google_id
        providers = set(user.auth_providers) | {AuthProvider.GOOGLE.value}
        updates["auth_providers"] = sorted(providers)
        await db.users.update_one({"_id": user.id}, {"$set": updates})
        user = User.from_mongo(await db.users.find_one({"_id": user.id}))
    else:
        user = User(
            email=email, google_id=google_id, email_verified=True,
            auth_providers=[AuthProvider.GOOGLE.value], password_hash=None,
        )
        await db.users.insert_one(user.to_mongo())
        await audit_service.record(audit_service.ACCOUNT_CREATED, actor_user_id=user.id,
                                   metadata={"provider": "GOOGLE"}, ip=ip)

    await _issue_session(user, response, ip)
    await audit_service.record(audit_service.ACCOUNT_LOGIN, actor_user_id=user.id,
                               metadata={"provider": "GOOGLE"}, ip=ip)
    return await user_service.session_view(user)


@router.get("/me")
async def me(user: User = Depends(get_current_user)):
    return await user_service.session_view(user)


@router.post("/refresh")
async def refresh(request: Request, response: Response):
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise unauthorized()
    try:
        payload = decode_token(token)
    except jwt.InvalidTokenError:
        raise unauthorized()
    if payload.get("type") != "refresh":
        raise unauthorized()
    session = await db.sessions.find_one({"jti": payload.get("jti")})
    if not session:
        raise unauthorized()
    doc = await db.users.find_one({"_id": payload.get("sub")})
    if not doc:
        raise unauthorized()
    user = User.from_mongo(doc)
    if user.status != AccountStatus.ACTIVE.value:
        raise account_suspended()
    set_auth_cookies(response, create_access_token(user.id, user.role, user.token_version))
    return {"ok": True}


@router.post("/logout")
async def logout(request: Request, response: Response, user: User = Depends(get_current_user)):
    token = request.cookies.get(REFRESH_COOKIE)
    if token:
        try:
            payload = decode_token(token)
            await db.sessions.delete_one({"jti": payload.get("jti")})
        except jwt.InvalidTokenError:
            pass
    clear_auth_cookies(response)
    await audit_service.record(audit_service.ACCOUNT_LOGOUT, actor_user_id=user.id,
                               ip=client_ip(request))
    return {"ok": True}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, request: Request):
    ip = client_ip(request)
    rate_limit(f"forgot:{ip}", limit=10, window_seconds=600)
    email = payload.email.lower().strip()
    doc = await db.users.find_one({"email": email})
    result = {
        "ok": True,
        "message": "If an account exists for this email, a reset token has been issued.",
        "delivery": "DEV_MODE",
    }
    if not doc:
        return result
    token = generate_token()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=config.PASSWORD_RESET_TTL_MINUTES)
    await db.password_reset_tokens.insert_one({
        "_id": new_id(),
        "user_id": doc["_id"],
        "token_hash": hash_token(token),
        "created_at": utcnow_iso(),
        "expires_at": expires_at,
        "used": False,
    })
    # Phase 1 development delivery: the token is returned by the API.
    # A real email provider plugs in here without changing the auth architecture.
    result["reset_token"] = token
    result["expires_at"] = expires_at.isoformat()
    return result


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, request: Request):
    ip = client_ip(request)
    rate_limit(f"reset:{ip}", limit=15, window_seconds=600)
    doc = await db.password_reset_tokens.find_one({"token_hash": hash_token(payload.token)})
    if not doc or doc.get("used"):
        raise invalid_request("This reset link is invalid or has already been used.")
    expires_at = doc["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise invalid_request("This reset link has expired. Please request a new one.")

    now = utcnow_iso()
    await db.users.update_one(
        {"_id": doc["user_id"]},
        {"$set": {"password_hash": hash_password(payload.password), "updated_at": now},
         "$inc": {"token_version": 1}},
    )
    await db.password_reset_tokens.update_one({"_id": doc["_id"]}, {"$set": {"used": True}})
    await db.sessions.delete_many({"user_id": doc["user_id"]})
    await audit_service.record(audit_service.PASSWORD_RESET, actor_user_id=doc["user_id"], ip=ip)
    return {"ok": True, "message": "Password updated. Please log in."}


@router.post("/change-password")
async def change_password(payload: ChangePasswordRequest, request: Request, response: Response,
                          user: User = Depends(get_current_user)):
    ip = client_ip(request)
    rate_limit(f"changepw:{user.id}", limit=10, window_seconds=600)
    if not user.password_hash:
        raise invalid_request("This account signs in with Google and has no password set.")
    if not verify_password(payload.current_password, user.password_hash):
        raise unauthorized("Your current password is incorrect.")
    now = utcnow_iso()
    await db.users.update_one(
        {"_id": user.id},
        {"$set": {"password_hash": hash_password(payload.new_password), "updated_at": now},
         "$inc": {"token_version": 1}},
    )
    await db.sessions.delete_many({"user_id": user.id})
    fresh = User.from_mongo(await db.users.find_one({"_id": user.id}))
    await _issue_session(fresh, response, ip)
    await audit_service.record(audit_service.PASSWORD_CHANGED, actor_user_id=user.id, ip=ip)
    return {"ok": True, "message": "Password changed. Other sessions have been signed out."}
