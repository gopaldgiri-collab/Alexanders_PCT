from fastapi import APIRouter

from .. import config

router = APIRouter(tags=["config"])


@router.get("/config")
async def platform_config():
    return {
        "phase": 1,
        "currency": config.CURRENCY_CODE,
        "initial_balance": str(config.INITIAL_ALEX_BALANCE),
        "feature_flags": config.FEATURE_FLAGS,
        "identity_format": f"{config.ALEXANDER_ID_PREFIX}_[LETTER]_[NUMBER]",
        "max_avatar_bytes": config.MAX_AVATAR_BYTES,
    }
