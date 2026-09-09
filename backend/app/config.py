"""Central game/platform configuration. Phase 1 values only."""
import os

CURRENCY_CODE = "ALEX"
CURRENCY_DECIMALS = 0

# Never hard-code the starting balance elsewhere in the application.
INITIAL_ALEX_BALANCE = int(os.environ.get("INITIAL_ALEX_BALANCE", "1000000"))

# ---------------------------------------------------------------------------
# Phase 2 — ALEX economy configuration (single source of truth)
# ---------------------------------------------------------------------------
# Documentation only. Real-money purchasing is NOT implemented in any phase yet.
USD_TO_ALEX_RATE = int(os.environ.get("USD_TO_ALEX_RATE", "1000000"))

MIN_TRANSFER_ALEX = int(os.environ.get("MIN_TRANSFER_ALEX", "1"))
MAX_TRANSFER_ALEX = int(os.environ.get("MAX_TRANSFER_ALEX", "100000000000"))
DAILY_TRANSFER_LIMIT_ALEX = int(os.environ.get("DAILY_TRANSFER_LIMIT_ALEX", "500000000000"))
TRANSFER_MESSAGE_MAX_LENGTH = 140

# Upper sanity bound for a single submitted amount (guards absurd payloads).
MAX_TRANSACTION_DIGITS = 30

# Optimistic concurrency retries for compare-and-swap balance updates.
BALANCE_CAS_MAX_ATTEMPTS = 8

TRANSACTION_PAGE_SIZE = 20
TRANSACTION_PAGE_MAX_SIZE = 100

# ---------------------------------------------------------------------------
# Phase 3 — Universal Asset Engine, ownership and marketplace
# ---------------------------------------------------------------------------
# The Alexander 10% resale rule, expressed as exact integer arithmetic.
# minimum resale = ceil(previous completed acquisition price * 11 / 10)
RESALE_MULTIPLIER_NUMERATOR = 11
RESALE_MULTIPLIER_DENOMINATOR = 10

ASSET_CODE_PREFIX = "AST"

# Category -> (code fragment, allowed types). Extend here, never in business logic.
ASSET_CATEGORIES = {
    "PROPERTY": {"code": "PROP", "types": [
        "APARTMENT", "PENTHOUSE", "VILLA", "HOUSE", "OFFICE", "COMMERCIAL_SPACE", "HOTEL",
    ]},
    "LAND": {"code": "LAND", "types": ["PLOT", "ESTATE", "ISLAND", "DEVELOPMENT_SITE"]},
    "BUILDING": {"code": "BLDG", "types": ["TOWER", "RESIDENTIAL_BLOCK", "COMPLEX"]},
    "VEHICLE": {"code": "VEH", "types": [
        "CAR", "LUXURY_CAR", "SUPERCAR", "PRIVATE_JET", "HELICOPTER", "YACHT",
    ]},
    "LANDMARK": {"code": "LMK", "types": [
        "ICONIC_BUILDING", "LANDMARK", "TOURIST_DESTINATION", "DIGITAL_REPRESENTATION",
    ]},
    "DIGITAL_OBJECT": {"code": "DIGI", "types": ["COLLECTIBLE", "ART", "DISPLAY_OBJECT", "DIGITAL_ITEM"]},
    "EXPERIENCE": {"code": "EXP", "types": ["TRAVEL", "PRIVATE_EVENT", "ACCESS_PASS"]},
    # Reserved for later phases — architecture only, no business systems yet.
    "BUSINESS": {"code": "BUS", "types": []},
    "COMPANY": {"code": "COMP", "types": []},
    "BRAND": {"code": "BRND", "types": []},
    "CREATOR_PRODUCT": {"code": "CRTR", "types": []},
    "COUNTRY": {"code": "CTRY", "types": []},
    "TERRITORY": {"code": "TERR", "types": []},
    "EVENT": {"code": "EVNT", "types": []},
    "SERVICE": {"code": "SRVC", "types": []},
}

TRADEABLE_CATEGORIES = [
    "PROPERTY", "LAND", "BUILDING", "VEHICLE", "LANDMARK", "DIGITAL_OBJECT", "EXPERIENCE",
]

ASSET_PAGE_SIZE = 12
ASSET_PAGE_MAX_SIZE = 48

# Every Alexander asset is a digital representation inside the game world.
ASSET_DISCLAIMER = (
    "Alexander assets are digital items inside the Alexander world. Owning an Alexander "
    "asset conveys no real-world property, company, brand or territory rights."
)

# No platform commission is charged in Phase 3; kept configurable for later phases.
MARKETPLACE_FEE_BASIS_POINTS = 0

# ---------------------------------------------------------------------------
# Phase 4 — digital world, citizen location and travel
# ---------------------------------------------------------------------------
WORLD_CODE = "WORLD-ALEXANDER"
WORLD_NAME = "Alexander"

# Every new citizen starts here. Configured once, referenced everywhere.
DEFAULT_STARTING_CITY_CODE = os.environ.get("DEFAULT_STARTING_CITY_CODE", "DXB")

# Travel is a world mechanic in Phase 4 — it costs no ALEX.
TRAVEL_COST_ALEX = 0
TRAVEL_DURATION_SECONDS = 0  # instant arrival in Phase 4

WORLD_PAGE_SIZE = 24

PRESENCE_STATES = ["AT_HOME", "IN_CITY", "AT_PLACE", "AT_PROPERTY", "TRAVELLING", "OFFLINE"]
LOCATION_VISIBILITY = ["PRIVATE", "FRIENDS_ONLY", "PUBLIC"]
DEFAULT_LOCATION_VISIBILITY = "PRIVATE"

PLACE_TYPES = [
    "LANDMARK", "PUBLIC_PLACE", "RESIDENTIAL", "COMMERCIAL", "ENTERTAINMENT",
    "TRANSPORT", "SHOPPING", "HOSPITALITY", "OFFICE", "PARK", "EXPERIENCE_LOCATION",
]

RESIDENTIAL_ASSET_TYPES = ["APARTMENT", "PENTHOUSE", "VILLA", "HOUSE"]

WORLD_DISCLAIMER = (
    "Alexander countries, cities and places are digital-world locations. They convey no "
    "real-world property, political or governmental rights."
)

# Alexander public identity structure: Alexander_[LETTER]_[NUMBER]
ALEXANDER_ID_PREFIX = os.environ.get("ALEXANDER_ID_PREFIX", "Alexander")
ALEXANDER_ID_SEPARATOR = "_"
ALEXANDER_ID_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALEXANDER_ID_MIN_NUMBER = 1
ALEXANDER_ID_MAX_NUMBER = 999
ALEXANDER_ID_MAX_ATTEMPTS = 40

# ---------------------------------------------------------------------------
# Phase 5 — digital society, citizen interaction and social life
# ---------------------------------------------------------------------------
# Public profile visibility. Sensitive data is protected independently of this.
PROFILE_VISIBILITY_OPTIONS = ["PUBLIC", "LIMITED", "PRIVATE"]
DEFAULT_PROFILE_VISIBILITY = "PUBLIC"

# A short digital title is a profile attribute only — it is NOT employment.
DIGITAL_TITLE_MAX_LENGTH = 40
SUGGESTED_DIGITAL_TITLES = [
    "Digital Investor", "Explorer", "Collector", "Entrepreneur",
    "Builder", "Traveler", "Visionary", "Citizen",
]
PROFILE_BIO_MAX_LENGTH = 280

# Featured holdings are configured here, never hard-coded in the frontend.
FEATURED_ASSETS_MAX = int(os.environ.get("FEATURED_ASSETS_MAX", "6"))

# Messaging
MESSAGE_MAX_LENGTH = int(os.environ.get("MESSAGE_MAX_LENGTH", "2000"))
MESSAGE_PAGE_SIZE = 30
MESSAGE_PAGE_MAX_SIZE = 100
CONVERSATION_PAGE_SIZE = 20
CONVERSATION_PAGE_MAX_SIZE = 50
MESSAGE_PERMISSION_OPTIONS = ["ANYONE", "CONNECTIONS_ONLY", "NOBODY"]
DEFAULT_MESSAGE_PERMISSION = "CONNECTIONS_ONLY"

# Connections
CONNECTION_PERMISSION_OPTIONS = ["ANYONE", "CONNECTIONS_OF_CONNECTIONS", "NOBODY"]
DEFAULT_CONNECTION_PERMISSION = "ANYONE"
CONNECTION_REQUEST_MESSAGE_MAX_LENGTH = 200

# Discovery / directory
CITIZEN_PAGE_SIZE = 12
CITIZEN_PAGE_MAX_SIZE = 48
# Bounded discovery scan window — discovery never loads every citizen.
CITIZEN_SCAN_LIMIT = int(os.environ.get("CITIZEN_SCAN_LIMIT", "500"))
NEARBY_CITIZEN_LIMIT = 12
NOTIFICATION_PAGE_SIZE = 20
NOTIFICATION_PAGE_MAX_SIZE = 50
ACTIVITY_PAGE_SIZE = 20
ACTIVITY_PAGE_MAX_SIZE = 50

# Digital presence (no real-time infrastructure — derived from last activity).
PRESENCE_ONLINE_WINDOW_SECONDS = int(os.environ.get("PRESENCE_ONLINE_WINDOW_SECONDS", "300"))
PRESENCE_RECENT_WINDOW_SECONDS = int(os.environ.get("PRESENCE_RECENT_WINDOW_SECONDS", "86400"))
PRESENCE_STATUSES = ["ONLINE", "RECENTLY_ACTIVE", "OFFLINE"]

# Social abuse protection. (key, limit, window_seconds)
SOCIAL_RATE_LIMITS = {
    "FOLLOW": (40, 60),
    "CONNECTION_REQUEST": (30, 3600),
    "CONNECTION_RESPONSE": (60, 60),
    "BLOCK": (20, 60),
    "MESSAGE": (30, 60),
    "MESSAGE_BURST": (8, 10),
    "REPORT": (5, 3600),
    "SEARCH": (60, 60),
    "PROFILE_UPDATE": (20, 300),
}

# Badges are derived server-side. Clients can never award them.
BADGE_DEFINITIONS = {
    "EARLY_CITIZEN": {
        "label": "Early Citizen",
        "description": "Among the first citizens of Alexander.",
    },
    "FIRST_HOME": {
        "label": "First Home",
        "description": "Established a digital home in the Alexander world.",
    },
    "PROPERTY_OWNER": {
        "label": "Property Owner",
        "description": "Owns property inside the Alexander world.",
    },
    "WORLD_EXPLORER": {
        "label": "World Explorer",
        "description": "Has travelled widely across the Alexander world.",
    },
    "COLLECTOR": {
        "label": "Collector",
        "description": "Holds a diverse portfolio of digital asset types.",
    },
}
# Configurable thresholds — never hard-code user IDs for recognition.
EARLY_CITIZEN_MAX_CITIZENS = int(os.environ.get("EARLY_CITIZEN_MAX_CITIZENS", "1000"))
WORLD_EXPLORER_MIN_CITIES = int(os.environ.get("WORLD_EXPLORER_MIN_CITIES", "5"))
COLLECTOR_MIN_CATEGORIES = int(os.environ.get("COLLECTOR_MIN_CATEGORIES", "3"))

SOCIAL_DISCLAIMER = (
    "Alexander citizens are anonymous digital identities. Portfolio values are digital-world "
    "ALEX holdings and are not a real-world net worth."
)

ACCESS_TOKEN_MINUTES = 30
REFRESH_TOKEN_DAYS = 7
PASSWORD_RESET_TTL_MINUTES = 30
MIN_PASSWORD_LENGTH = 8

LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_MINUTES = 15

MAX_AVATAR_BYTES = 2 * 1024 * 1024
ALLOWED_AVATAR_TYPES = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
}

APP_STORAGE_PREFIX = "alexander"

# Phase 1 enables Phase 1 functionality only.
FEATURE_FLAGS = {
    "IDENTITY": True,
    "ONBOARDING": True,
    "WALLET_READ": True,
    "PROFILE": True,
    "SETTINGS": True,
    "ADMIN_FOUNDATION": True,
    "ALEX_ECONOMY": True,
    "ALEX_TRANSFERS": True,
    "ALEX_LEDGER": True,
    "ASSETS": True,
    "OWNERSHIP": True,
    "MARKETPLACE": True,
    "WORLD_ENABLED": True,
    "WORLD_DIRECTORY_ENABLED": True,
    "TRAVEL_ENABLED": True,
    "LOCATION_PRESENCE_ENABLED": True,
    "SOCIAL": True,
    "SOCIAL_ENABLED": True,
    "CITIZEN_DIRECTORY_ENABLED": True,
    "MESSAGING_ENABLED": True,
    "NOTIFICATIONS_ENABLED": True,
    "ACTIVITY_ENABLED": True,
    "SOCIAL_BADGES_ENABLED": True,
    # Wealth leaderboards stay optional by default — Alexander is a digital life,
    # not only a wealth competition.
    "PORTFOLIO_RANKING_ENABLED": False,
    "BUSINESS": False,
    "CREATOR": False,
    "BRANDS": False,
    "AI_WORLD": False,
    "EVENTS": False,
    "WORK": False,
}

PRESET_AVATARS = [
    {
        "id": "aurelia",
        "name": "Aurelia",
        "url": "https://images.unsplash.com/photo-1729767559071-32ad5d1e3534?crop=entropy&cs=srgb&fm=jpg&q=85&w=400",
    },
    {
        "id": "obsidian",
        "name": "Obsidian",
        "url": "https://images.unsplash.com/photo-1698500278205-bf650c97a1f3?crop=entropy&cs=srgb&fm=jpg&q=85&w=400",
    },
    {
        "id": "chrono",
        "name": "Chrono",
        "url": "https://images.unsplash.com/photo-1667832273606-c4a9e46c7d1a?crop=entropy&cs=srgb&fm=jpg&q=85&w=400",
    },
    {
        "id": "kinetic",
        "name": "Kinetic",
        "url": "https://images.unsplash.com/photo-1741356474365-5f0041f89eaa?crop=entropy&cs=srgb&fm=jpg&q=85&w=400",
    },
]

PRESET_AVATAR_IDS = {p["id"] for p in PRESET_AVATARS}
