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

# Alexander public identity structure: Alexander_[LETTER]_[NUMBER]
ALEXANDER_ID_PREFIX = os.environ.get("ALEXANDER_ID_PREFIX", "Alexander")
ALEXANDER_ID_SEPARATOR = "_"
ALEXANDER_ID_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALEXANDER_ID_MIN_NUMBER = 1
ALEXANDER_ID_MAX_NUMBER = 999
ALEXANDER_ID_MAX_ATTEMPTS = 40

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
    "MARKETPLACE": False,
    "SOCIAL": False,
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
