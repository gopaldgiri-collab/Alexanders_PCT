from ..db import db
from ..models import AuditLog

# Phase 1 audit actions (the immutable financial ledger arrives in Phase 2).
ACCOUNT_CREATED = "ACCOUNT_CREATED"
ACCOUNT_LOGIN = "ACCOUNT_LOGIN"
ACCOUNT_LOGOUT = "ACCOUNT_LOGOUT"
IDENTITY_CREATED = "ALEXANDER_ID_CREATED"
WALLET_CREATED = "WALLET_CREATED"
INITIAL_ALLOCATION = "INITIAL_ALEX_ALLOCATION"
PROFILE_UPDATED = "PROFILE_UPDATED"
AVATAR_UPDATED = "AVATAR_UPDATED"
PASSWORD_CHANGED = "PASSWORD_CHANGED"
PASSWORD_RESET = "PASSWORD_RESET"
ACCOUNT_STATUS_CHANGED = "ACCOUNT_STATUS_CHANGED"
ONBOARDING_COMPLETED = "ONBOARDING_COMPLETED"
SETTINGS_UPDATED = "SETTINGS_UPDATED"


async def record(action: str, actor_user_id=None, target_user_id=None, metadata=None, ip=None):
    entry = AuditLog(
        action=action,
        actor_user_id=actor_user_id,
        target_user_id=target_user_id or actor_user_id,
        metadata=metadata or {},
        ip=ip,
    )
    await db.audit_logs.insert_one(entry.to_mongo())
    return entry
