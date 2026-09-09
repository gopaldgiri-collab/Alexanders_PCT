from fastapi import APIRouter

from .. import config

router = APIRouter(tags=["config"])


@router.get("/config")
async def platform_config():
    return {
        "phase": 7,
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
        "social": {
            "profile_visibility_options": config.PROFILE_VISIBILITY_OPTIONS,
            "default_profile_visibility": config.DEFAULT_PROFILE_VISIBILITY,
            "message_permission_options": config.MESSAGE_PERMISSION_OPTIONS,
            "default_message_permission": config.DEFAULT_MESSAGE_PERMISSION,
            "connection_permission_options": config.CONNECTION_PERMISSION_OPTIONS,
            "default_connection_permission": config.DEFAULT_CONNECTION_PERMISSION,
            "digital_title_max_length": config.DIGITAL_TITLE_MAX_LENGTH,
            "bio_max_length": config.PROFILE_BIO_MAX_LENGTH,
            "suggested_titles": config.SUGGESTED_DIGITAL_TITLES,
            "featured_assets_max": config.FEATURED_ASSETS_MAX,
            "message_max_length": config.MESSAGE_MAX_LENGTH,
            "presence_statuses": config.PRESENCE_STATUSES,
            "badges": config.BADGE_DEFINITIONS,
            "disclaimer": config.SOCIAL_DISCLAIMER,
        },
        "work": {
            "work_types": config.WORK_TYPES,
            "min_reward_alex": str(config.WORK_MIN_REWARD_ALEX),
            "max_reward_alex": str(config.WORK_MAX_REWARD_ALEX),
            "max_open_listings": config.WORK_MAX_OPEN_LISTINGS,
            "title_max_length": config.WORK_TITLE_MAX_LENGTH,
            "description_max_length": config.WORK_DESCRIPTION_MAX_LENGTH,
            "skill_categories": config.SKILL_CATEGORIES,
            "skill_levels": config.SKILL_LEVEL_NAMES,
            "product_types": config.PRODUCT_TYPES,
            "career_title_max_length": config.CAREER_TITLE_MAX_LENGTH,
            "achievements": config.ACHIEVEMENT_DEFINITIONS,
            "disclaimer": config.WORK_DISCLAIMER,
        },
        "business": {
            "categories": [
                {"category": code, "label": definition["label"],
                 "industries": definition["industries"]}
                for code, definition in config.BUSINESS_CATEGORIES.items()
            ],
            "statuses": config.BUSINESS_STATUSES,
            "visibility_options": config.BUSINESS_VISIBILITY_OPTIONS,
            "roles": {role: definition["label"]
                      for role, definition in config.BUSINESS_ROLES.items()},
            "levels": config.BUSINESS_LEVELS,
            "achievements": config.BUSINESS_ACHIEVEMENT_DEFINITIONS,
            "max_per_citizen": config.BUSINESS_MAX_PER_CITIZEN,
            "min_capital_alex": str(config.BUSINESS_MIN_CAPITAL_ALEX),
            "max_capital_alex": str(config.BUSINESS_MAX_CAPITAL_ALEX),
            "max_salary_alex": str(config.BUSINESS_MAX_SALARY_ALEX),
            "ownership_units_total": config.BUSINESS_OWNERSHIP_UNITS_TOTAL,
            "disclaimer": config.BUSINESS_DISCLAIMER,
        },
    }
