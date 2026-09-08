from fastapi import APIRouter

from .. import config

router = APIRouter(tags=["config"])


@router.get("/config")
async def platform_config():
    return {
        "phase": 4,
        "currency": config.CURRENCY_CODE,
        "currency_decimals": config.CURRENCY_DECIMALS,
        "initial_balance": str(config.INITIAL_ALEX_BALANCE),
        "feature_flags": config.FEATURE_FLAGS,
        "identity_format": f"{config.ALEXANDER_ID_PREFIX}_[LETTER]_[NUMBER]",
        "max_avatar_bytes": config.MAX_AVATAR_BYTES,
        "economy": {
            "min_transfer": str(config.MIN_TRANSFER_ALEX),
            "max_transfer": str(config.MAX_TRANSFER_ALEX),
            "daily_transfer_limit": str(config.DAILY_TRANSFER_LIMIT_ALEX),
            # Documentation only — real-money purchasing is not implemented.
            "planned_usd_to_alex_rate": str(config.USD_TO_ALEX_RATE),
        },
        "marketplace": {
            "resale_rule": "Minimum resale = previous completed acquisition price + 10%",
            "resale_multiplier": f"{config.RESALE_MULTIPLIER_NUMERATOR}/{config.RESALE_MULTIPLIER_DENOMINATOR}",
            "fee_basis_points": config.MARKETPLACE_FEE_BASIS_POINTS,
            "page_size": config.ASSET_PAGE_SIZE,
        },
        "asset_disclaimer": config.ASSET_DISCLAIMER,
        "world": {
            "code": config.WORLD_CODE,
            "name": config.WORLD_NAME,
            "default_starting_city": config.DEFAULT_STARTING_CITY_CODE,
            "travel_cost_alex": str(config.TRAVEL_COST_ALEX),
            "place_types": config.PLACE_TYPES,
            "location_visibility_options": config.LOCATION_VISIBILITY,
            "disclaimer": config.WORLD_DISCLAIMER,
        },
    }
