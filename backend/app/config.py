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

# ---------------------------------------------------------------------------
# Phase 6 — digital work, skills, earning and creation
# ---------------------------------------------------------------------------
# Skill catalogue. Extend here (or seed into the database) — never in the frontend.
SKILL_CATEGORIES = {
    "TECHNOLOGY": ["SOFTWARE_DEVELOPMENT", "AI", "CYBERSECURITY", "CLOUD", "DATA",
                   "WEB_DEVELOPMENT"],
    "BUSINESS": ["SALES", "MARKETING", "BUSINESS_DEVELOPMENT", "ENTREPRENEURSHIP", "FINANCE",
                 "STRATEGY"],
    "CREATIVE": ["GRAPHIC_DESIGN", "UI_UX", "PHOTOGRAPHY", "VIDEO", "WRITING", "MUSIC"],
    "PROFESSIONAL": ["CONSULTING", "PROJECT_MANAGEMENT", "RESEARCH", "EDUCATION", "OPERATIONS"],
}
SKILL_LEVEL_NAMES = [
    "Beginner", "Novice", "Learner", "Skilled", "Competent",
    "Advanced", "Expert", "Master", "Elite", "Legendary",
]
SKILL_MAX_LEVEL = 10
# Cumulative XP required to reach each skill level (index 0 = level 1).
SKILL_LEVEL_XP = [0, 250, 750, 1750, 3500, 6000, 10000, 16000, 25000, 40000]
CAREER_LEVEL_XP_STEP = int(os.environ.get("CAREER_LEVEL_XP_STEP", "500"))
CAREER_TITLE_MAX_LENGTH = 48

WORK_TYPES = ["TASK", "FREELANCE", "PROJECT", "CONTRACT"]
WORK_STATUSES = ["DRAFT", "OPEN", "CLOSED", "IN_PROGRESS", "SUBMITTED", "COMPLETED", "CANCELLED"]
APPLICATION_STATUSES = ["APPLIED", "SHORTLISTED", "ACCEPTED", "REJECTED", "WITHDRAWN"]
WORK_ORDER_STATUSES = ["IN_PROGRESS", "SUBMITTED", "APPROVED", "REJECTED", "CANCELLED",
                       "COMPLETED"]
WORK_TITLE_MAX_LENGTH = 120
WORK_DESCRIPTION_MAX_LENGTH = 2000
WORK_SUBMISSION_MAX_LENGTH = 4000
WORK_MIN_REWARD_ALEX = int(os.environ.get("WORK_MIN_REWARD_ALEX", "10000"))
WORK_MAX_REWARD_ALEX = int(os.environ.get("WORK_MAX_REWARD_ALEX", "50000000000"))
WORK_MAX_OPEN_LISTINGS = int(os.environ.get("WORK_MAX_OPEN_LISTINGS", "20"))
WORK_MAX_DURATION_DAYS = 365
WORK_PAGE_SIZE = 12
WORK_PAGE_MAX_SIZE = 48
# XP awarded on approved work, by type. Server-side only.
WORK_XP_REWARD = {"TASK": 120, "FREELANCE": 250, "PROJECT": 600, "CONTRACT": 900}
WORK_REVIEW_COMMENT_MAX_LENGTH = 500

PRODUCT_TYPES = ["SOFTWARE", "TEMPLATE", "DESIGN", "DOCUMENT", "COURSE", "TOOL", "GAME",
                 "EXPERIENCE", "OTHER"]
PRODUCT_STATUSES = ["DRAFT", "PUBLISHED", "UNPUBLISHED", "SUSPENDED"]
PRODUCT_TITLE_MAX_LENGTH = 120
PRODUCT_DESCRIPTION_MAX_LENGTH = 2000
PRODUCT_MIN_PRICE_ALEX = int(os.environ.get("PRODUCT_MIN_PRICE_ALEX", "0"))
PRODUCT_MAX_PRICE_ALEX = int(os.environ.get("PRODUCT_MAX_PRICE_ALEX", "50000000000"))
PRODUCT_PUBLISH_XP = 300
PRODUCT_PAGE_SIZE = 12

# Learning activities improve skills. XP is applied server-side, once per activity.
LEARNING_ACTIVITIES = [
    {"code": "REACT_FUNDAMENTALS", "title": "React Fundamentals", "skill": "WEB_DEVELOPMENT",
     "xp": 250, "summary": "Components, state and composition."},
    {"code": "AI_BASICS", "title": "AI Basics", "skill": "AI", "xp": 300,
     "summary": "Models, prompts and applied intelligence."},
    {"code": "SALES_CHALLENGE", "title": "Sales Challenge", "skill": "SALES", "xp": 500,
     "summary": "Position value and close a digital deal."},
    {"code": "DESIGN_SYSTEMS", "title": "Design Systems", "skill": "UI_UX", "xp": 250,
     "summary": "Tokens, hierarchy and premium interfaces."},
    {"code": "BUSINESS_STRATEGY", "title": "Business Strategy", "skill": "STRATEGY", "xp": 300,
     "summary": "Build a durable digital advantage."},
    {"code": "SECURE_ENGINEERING", "title": "Secure Engineering", "skill": "CYBERSECURITY",
     "xp": 350, "summary": "Protect citizens, data and value."},
]

# Challenges are verified server-side from real activity — clients cannot claim rewards.
CHALLENGES = [
    {"code": "DAILY_WORK", "period": "DAILY", "title": "Complete approved work",
     "description": "Have one piece of work approved today.", "xp": 500,
     "alex": 100000, "rule": "WORK_APPROVED"},
    {"code": "DAILY_LEARNING", "period": "DAILY", "title": "Learn something new",
     "description": "Complete one learning activity today.", "xp": 250,
     "alex": 50000, "rule": "LEARNING_COMPLETED"},
    {"code": "CREATOR_FIRST_PRODUCT", "period": "ONCE", "title": "Creator challenge",
     "description": "Publish your first digital product.", "xp": 1000,
     "alex": 250000, "rule": "PRODUCT_PUBLISHED"},
    {"code": "FIRST_APPLICATION", "period": "ONCE", "title": "Enter the work market",
     "description": "Apply for your first piece of digital work.", "xp": 200,
     "alex": 25000, "rule": "APPLICATION_CREATED"},
]
# Hard ceiling on system-generated ALEX per challenge claim (economic safety).
CHALLENGE_MAX_ALEX_REWARD = int(os.environ.get("CHALLENGE_MAX_ALEX_REWARD", "1000000"))

ACHIEVEMENT_DEFINITIONS = {
    "FIRST_JOB": {"label": "First Job", "description": "Complete your first piece of work."},
    "FIRST_MILLION": {"label": "First Million",
                      "description": "Earn 1,000,000 ALEX from digital work."},
    "CREATOR": {"label": "Creator", "description": "Publish your first digital product."},
    "ENTREPRENEUR": {"label": "Entrepreneur", "description": "Create your first work listing."},
    "SKILL_MASTER": {"label": "Master", "description": "Reach the highest level in a skill."},
    "GLOBAL_CITIZEN": {"label": "Global Citizen",
                       "description": "Work with citizens from five cities."},
}
ACHIEVEMENT_FIRST_MILLION_ALEX = 1000000
ACHIEVEMENT_GLOBAL_CITIZEN_CITIES = 5

LEADERBOARD_SIZE = 10
WORK_RATE_LIMITS = {
    "WORK_CREATE": (20, 3600),
    "WORK_APPLY": (40, 3600),
    "WORK_ACTION": (60, 60),
    "PRODUCT_CREATE": (20, 3600),
    "PRODUCT_PURCHASE": (30, 3600),
    "LEARNING": (60, 3600),
    "CHALLENGE": (30, 3600),
}
WORK_DISCLAIMER = (
    "Alexander work, careers and digital products exist inside the Alexander world. ALEX is a "
    "virtual game currency and Alexander work is not real-world employment."
)

# ---------------------------------------------------------------------------
# Phase 7 — digital business, entrepreneurship and organizations
#
# Businesses are fictional digital organizations inside Alexander. They hold no
# real-world legal standing, issue no securities and never touch real money.
# All business ALEX movement uses the Phase 2 economy service and the existing
# immutable ledger — Phase 7 adds no wallet, currency, ledger or marketplace.
# ---------------------------------------------------------------------------
BUSINESS_CODE_PREFIX = "BIZ"

# Allowed fictional business categories -> industries. Prohibited real-world
# activities (gambling, adult, weapons, drugs, fraud, crypto, lending,
# securities) are deliberately absent and additionally blocked by name/term
# screening below.
BUSINESS_CATEGORIES = {
    "TECHNOLOGY": {"label": "Technology", "industries": [
        "SOFTWARE", "ARTIFICIAL_INTELLIGENCE", "CLOUD", "CYBERSECURITY", "DATA", "ROBOTICS"]},
    "FINANCE_SIMULATION": {"label": "Finance Simulation", "industries": [
        "FINANCIAL_SIMULATION", "ANALYTICS", "ADVISORY_SIMULATION"]},
    "RETAIL": {"label": "Retail", "industries": ["RETAIL", "ECOMMERCE", "MARKETPLACE"]},
    "LUXURY": {"label": "Luxury", "industries": ["FASHION", "JEWELLERY", "WATCHES", "YACHTS"]},
    "HOSPITALITY": {"label": "Hospitality", "industries": ["HOTELS", "RESORTS", "CLUBS"]},
    "TRAVEL": {"label": "Travel", "industries": ["TRAVEL", "AVIATION", "EXPERIENCES"]},
    "MEDIA": {"label": "Media", "industries": ["PUBLISHING", "BROADCAST", "SOCIAL_MEDIA"]},
    "ENTERTAINMENT": {"label": "Entertainment", "industries": ["STUDIO", "MUSIC", "GAMING"]},
    "CONSULTING": {"label": "Consulting", "industries": ["STRATEGY", "OPERATIONS", "TECHNOLOGY"]},
    "DESIGN": {"label": "Design", "industries": ["PRODUCT_DESIGN", "BRANDING", "ARCHITECTURE"]},
    "EDUCATION": {"label": "Education", "industries": ["LEARNING", "TRAINING", "ACADEMY"]},
    "HEALTHCARE_SIMULATION": {"label": "Healthcare Simulation", "industries": [
        "WELLNESS_SIMULATION", "HEALTH_TECH_SIMULATION"]},
    "AUTOMOTIVE": {"label": "Automotive", "industries": ["VEHICLES", "MOBILITY", "MOTORSPORT"]},
    "REAL_ESTATE": {"label": "Real Estate", "industries": [
        "RESIDENTIAL", "COMMERCIAL", "DEVELOPMENT", "PROPERTY_MANAGEMENT"]},
    "FOOD": {"label": "Food", "industries": ["RESTAURANTS", "FOOD_BRAND", "CATERING"]},
    "SERVICES": {"label": "Services", "industries": [
        "PROFESSIONAL_SERVICES", "LOGISTICS", "MAINTENANCE", "MARKETING"]},
    "DIGITAL_PRODUCTS": {"label": "Digital Products", "industries": [
        "DIGITAL_GOODS", "TEMPLATES", "TOOLS", "COURSES"]},
}

BUSINESS_STATUSES = ["DRAFT", "ACTIVE", "PAUSED", "SUSPENDED", "CLOSED"]
# Only these transitions are ever allowed, and only through business_service.
BUSINESS_STATUS_TRANSITIONS = {
    "DRAFT": ["ACTIVE", "CLOSED"],
    "ACTIVE": ["PAUSED", "SUSPENDED", "CLOSED"],
    "PAUSED": ["ACTIVE", "SUSPENDED", "CLOSED"],
    "SUSPENDED": ["ACTIVE", "CLOSED"],
    "CLOSED": [],
}
# Statuses allowed to create new economic activity (work, products, payroll).
BUSINESS_OPERATING_STATUSES = ["ACTIVE"]
# Statuses a citizen may see in discovery.
BUSINESS_DISCOVERABLE_STATUSES = ["ACTIVE", "PAUSED"]

BUSINESS_VISIBILITY_OPTIONS = ["PUBLIC", "LIMITED", "PRIVATE"]
DEFAULT_BUSINESS_VISIBILITY = "PUBLIC"

BUSINESS_PERMISSIONS = [
    "EDIT_BUSINESS", "MANAGE_MEMBERS", "MANAGE_OWNERSHIP", "MANAGE_WORK", "APPROVE_WORK",
    "MANAGE_PRODUCTS", "SPEND_TREASURY", "RUN_PAYROLL", "MANAGE_SETTINGS", "VIEW_FINANCE",
    "TRANSFER_OWNERSHIP", "CLOSE_BUSINESS",
]

# Server-side role -> permission matrix. Never trusted from a client payload.
BUSINESS_ROLES = {
    "FOUNDER": {"label": "Founder", "rank": 100, "owner": True,
                "permissions": list(BUSINESS_PERMISSIONS)},
    "CO_FOUNDER": {"label": "Co-Founder", "rank": 90, "owner": True, "permissions": [
        "EDIT_BUSINESS", "MANAGE_MEMBERS", "MANAGE_WORK", "APPROVE_WORK", "MANAGE_PRODUCTS",
        "SPEND_TREASURY", "RUN_PAYROLL", "MANAGE_SETTINGS", "VIEW_FINANCE"]},
    "OWNER": {"label": "Owner", "rank": 80, "owner": True, "permissions": [
        "EDIT_BUSINESS", "MANAGE_WORK", "APPROVE_WORK", "MANAGE_PRODUCTS", "VIEW_FINANCE"]},
    "CEO": {"label": "Chief Executive", "rank": 70, "owner": False, "permissions": [
        "EDIT_BUSINESS", "MANAGE_MEMBERS", "MANAGE_WORK", "APPROVE_WORK", "MANAGE_PRODUCTS",
        "RUN_PAYROLL", "MANAGE_SETTINGS", "VIEW_FINANCE"]},
    "EXECUTIVE": {"label": "Executive", "rank": 60, "owner": False, "permissions": [
        "MANAGE_WORK", "APPROVE_WORK", "MANAGE_PRODUCTS", "VIEW_FINANCE"]},
    "MANAGER": {"label": "Manager", "rank": 50, "owner": False, "permissions": [
        "MANAGE_WORK", "APPROVE_WORK", "MANAGE_PRODUCTS"]},
    "EMPLOYEE": {"label": "Employee", "rank": 20, "owner": False, "permissions": []},
    "CONTRACTOR": {"label": "Contractor", "rank": 10, "owner": False, "permissions": []},
}
BUSINESS_FOUNDER_ROLE = "FOUNDER"
BUSINESS_MEMBER_STATUSES = ["INVITED", "ACTIVE", "ON_LEAVE", "RESIGNED", "TERMINATED"]

# Fictional ownership is expressed in integer units (basis points). No floats,
# no securities, no dividends, no tradable shares.
BUSINESS_OWNERSHIP_UNITS_TOTAL = 10000

BUSINESS_NAME_MIN_LENGTH = 3
BUSINESS_NAME_MAX_LENGTH = 80
BUSINESS_SHORT_NAME_MAX_LENGTH = 24
BUSINESS_TAGLINE_MAX_LENGTH = 140
BUSINESS_DESCRIPTION_MAX_LENGTH = 2000
BUSINESS_STORY_MAX_LENGTH = 4000

BUSINESS_MAX_PER_CITIZEN = int(os.environ.get("BUSINESS_MAX_PER_CITIZEN", "5"))
BUSINESS_MIN_CAPITAL_ALEX = int(os.environ.get("BUSINESS_MIN_CAPITAL_ALEX", "100000"))
BUSINESS_MAX_CAPITAL_ALEX = int(os.environ.get("BUSINESS_MAX_CAPITAL_ALEX", "100000000000"))
BUSINESS_MAX_SALARY_ALEX = int(os.environ.get("BUSINESS_MAX_SALARY_ALEX", "50000000000"))
BUSINESS_MAX_OPEN_LISTINGS = int(os.environ.get("BUSINESS_MAX_OPEN_LISTINGS", "40"))
BUSINESS_MAX_MEMBERS = int(os.environ.get("BUSINESS_MAX_MEMBERS", "250"))
BUSINESS_PAGE_SIZE = 12
BUSINESS_PAGE_MAX_SIZE = 48
BUSINESS_ACTIVITY_PAGE_SIZE = 20

# Server-derived progression. A level can never be purchased or set by a client.
BUSINESS_LEVELS = [
    {"level": 1, "label": "Startup", "min_xp": 0},
    {"level": 2, "label": "Growing", "min_xp": 2500},
    {"level": 3, "label": "Established", "min_xp": 10000},
    {"level": 4, "label": "Recognized", "min_xp": 30000},
    {"level": 5, "label": "Major Enterprise", "min_xp": 75000},
    {"level": 6, "label": "Global Enterprise", "min_xp": 150000},
]
BUSINESS_XP = {
    "BUSINESS_LAUNCHED": 500,
    "MEMBER_HIRED": 400,
    "WORK_LISTING_CREATED": 100,
    "WORK_COMPLETED": 300,
    "PRODUCT_PUBLISHED": 500,
    "PRODUCT_SALE": 150,
    "PAYROLL_RUN": 200,
    "CAPITAL_CONTRIBUTED": 100,
}
# XP granted per whole million ALEX of settled business revenue.
BUSINESS_XP_PER_MILLION_REVENUE = 50

BUSINESS_ACHIEVEMENT_DEFINITIONS = {
    "FIRST_BUSINESS": {"label": "First Business",
                       "description": "Launch your first Alexander business."},
    "FIRST_EMPLOYEE": {"label": "First Employee", "description": "Bring your first citizen on board."},
    "FIRST_OPPORTUNITY": {"label": "First Opportunity",
                          "description": "Publish your first work opportunity."},
    "FIRST_PRODUCT": {"label": "First Product", "description": "Publish your first business product."},
    "FIRST_SALE": {"label": "First Sale", "description": "Complete your first product sale."},
    "FIRST_MILLION_REVENUE": {"label": "First Million",
                              "description": "Earn 1,000,000 ALEX of business revenue."},
    "TEN_EMPLOYEES": {"label": "Ten Employees", "description": "Employ ten citizens at once."},
    "HUNDRED_JOBS": {"label": "Hundred Engagements",
                     "description": "Complete one hundred pieces of work."},
    "TOP_EMPLOYER": {"label": "Top Employer",
                     "description": "Complete twenty engagements with a strong rating."},
    "HIGHLY_RATED": {"label": "Highly Rated", "description": "Reach a reputation of 85."},
    "GLOBAL_PRESENCE": {"label": "Global Presence",
                        "description": "Engage citizens across five cities."},
    "DIGITAL_EMPIRE": {"label": "Digital Empire",
                       "description": "Reach Global Enterprise level."},
}
BUSINESS_ACHIEVEMENT_FIRST_MILLION_ALEX = 1000000
BUSINESS_ACHIEVEMENT_EMPLOYEES = 10
BUSINESS_ACHIEVEMENT_JOBS = 100
BUSINESS_ACHIEVEMENT_TOP_EMPLOYER_JOBS = 20
BUSINESS_ACHIEVEMENT_REPUTATION = 85
BUSINESS_ACHIEVEMENT_CITIES = 5

# Reputation is derived only — no endpoint accepts a reputation value.
BUSINESS_REPUTATION_BASE = 50
BUSINESS_REPUTATION_MAX = 100
BUSINESS_REPUTATION_MIN = 0

# "Alexander Estimated Business Value" — a deterministic, fictional indicator.
# It never moves ALEX and is never supplied by a client.
BUSINESS_VALUATION_REVENUE_MULTIPLE = 3
BUSINESS_VALUATION_CAPITAL_WEIGHT = 1
BUSINESS_VALUATION_PER_EMPLOYEE = 500000
BUSINESS_VALUATION_PER_PRODUCT = 250000
BUSINESS_VALUATION_PER_COMPLETED_WORK = 100000

BUSINESS_RATE_LIMITS = {
    "BUSINESS_CREATE": (10, 3600),
    "BUSINESS_UPDATE": (60, 3600),
    "BUSINESS_MEMBER": (60, 3600),
    "BUSINESS_FINANCE": (40, 3600),
    "BUSINESS_ACTION": (90, 60),
}

# Names/terms that may never be claimed by a citizen business. Real-world brands
# are reserved for a future approved brand programme (not implemented here), and
# prohibited real-world activities are blocked outright.
BUSINESS_RESERVED_NAMES = {
    "alexander", "alexander official", "admin", "administrator", "system", "support",
    "moderator", "official", "staff", "root",
}
BUSINESS_RESERVED_BRAND_TERMS = {
    "nike", "pepsi", "apple", "google", "meta", "facebook", "amazon", "microsoft", "tesla",
    "coca cola", "cocacola", "samsung", "sony", "netflix", "adidas", "ferrari", "rolex",
    "gucci", "louis vuitton", "chanel", "bmw", "mercedes", "audi", "porsche", "toyota",
    "openai", "anthropic", "nvidia", "visa", "mastercard", "paypal", "stripe",
}
BUSINESS_PROHIBITED_TERMS = {
    "casino", "gambling", "betting", "bet", "lottery", "poker", "porn", "porno", "adult xxx",
    "escort", "weapon", "weapons", "gun", "guns", "ammo", "drug", "drugs", "cocaine",
    "cannabis", "narcotic", "fraud", "scam", "launder", "laundering", "hacking", "carding",
    "crypto", "cryptocurrency", "bitcoin", "ethereum", "token sale", "ico", "nft",
    "forex", "securities", "stock exchange", "hedge fund", "payday loan", "loan shark",
    "terror", "human trafficking",
}

BUSINESS_DISCLAIMER = (
    "Alexander businesses are fictional digital organizations that exist only inside the "
    "Alexander world. They are not real-world companies, they issue no shares or securities, "
    "and ALEX is a virtual game currency with no real-world value."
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
    "WORK": True,
    "WORK_MARKET_ENABLED": True,
    "SKILLS_ENABLED": True,
    "CAREER_ENABLED": True,
    "LEARNING_ENABLED": True,
    "CHALLENGES_ENABLED": True,
    "ACHIEVEMENTS_ENABLED": True,
    "CREATOR": True,
    "DIGITAL_PRODUCTS_ENABLED": True,
    "LEADERBOARDS_ENABLED": True,
    "BUSINESS": True,
    # Phase 7 — digital business, entrepreneurship and organizations.
    "BUSINESS_ENABLED": True,
    "BUSINESS_CREATION_ENABLED": True,
    "BUSINESS_TREASURY_ENABLED": True,
    "BUSINESS_HIRING_ENABLED": True,
    "BUSINESS_PAYROLL_ENABLED": True,
    "BUSINESS_PRODUCTS_ENABLED": True,
    "BUSINESS_SOCIAL_ENABLED": True,
    "BUSINESS_ACHIEVEMENTS_ENABLED": True,
    "BUSINESS_OWNERSHIP_TRANSFER_ENABLED": True,
    "BUSINESS_DIRECTORY_ENABLED": True,
    # ----- Social discovery pivot (Meet. Connect. Date. Live.) -----
    "PEOPLE_PROFILES_ENABLED": True,
    "DISCOVERY_ENABLED": True,
    "MATCHING_ENABLED": True,
    "DATING_ENABLED": True,
    "PROFILE_VIEWS_ENABLED": True,
    "CHAT_REACTIONS_ENABLED": True,
    # Dedicated social-experience flag. Deliberately NOT the reserved EVENTS flag.
    "SOCIAL_EXPERIENCES_ENABLED": True,
    "VERIFICATION_ENABLED": False,  # data model only — no provider integrated yet
    "PROFILE_GALLERY_ENABLED": True,
    "EXPERIENCE_CHAT_ENABLED": True,
    "FIRST_DATE_IDEAS_ENABLED": True,
    "SAFETY_DASHBOARD_ENABLED": True,
    # Reserved for later phases — architecture only, no implementation.
    "BRANDS": False,
    "AI_WORLD": False,
    "EVENTS": False,
}

# ---------------------------------------------------------------------------
# Social discovery, dating and experiences
# ---------------------------------------------------------------------------
MINIMUM_AGE = 18
MAXIMUM_AGE = 100
PEOPLE_INTRO_MAX_LENGTH = 400
PEOPLE_TEXT_MAX_LENGTH = 280
PEOPLE_SHORT_TEXT_MAX_LENGTH = 80
PEOPLE_LIST_MAX = 12
PEOPLE_INTERESTS_MAX = 25

# Partner intents — people choose what they want; nobody appears everywhere by default.
LOOKING_FOR_OPTIONS = {
    "DATING": "Dating",
    "FRIENDSHIP": "Friendship",
    "MEETING_PEOPLE": "Meeting people",
    "NETWORKING": "Networking",
    "ACTIVITIES": "Activity partners",
    "TRAVEL": "Travel partners",
    "SPORTS": "Sports partners",
    "STUDY": "Study partners",
    "CREATIVE": "Creative partners",
    "GAMING": "Gaming partners",
    "EVENTS": "Event partners",
}

# Deeper, category-based interests. Items are unique across the catalog so a single
# `interests` list keeps working for matching, filters, starters and city stats.
# The first item of Books / Movies / Music is the broad umbrella interest.
INTEREST_CATALOG = {
    "Books": ["Books", "Fiction", "Business books", "Self-help", "Romance novels", "Mystery",
              "Biography", "Tech books", "History", "Philosophy", "Comics", "Poetry"],
    "Movies": ["Movies", "Bollywood films", "Hollywood films", "Korean dramas", "Action films",
               "Comedy films", "Romance films", "Thrillers", "Sci-fi", "Documentaries", "Drama",
               "Anime", "Marvel"],
    "Music": ["Music", "Bollywood music", "Pop", "Rock", "Hip-hop", "Classical music", "EDM",
              "Indie", "Jazz", "Punjabi music", "Marathi music", "K-pop", "Live concerts"],
    "Sports": ["Cricket", "Football", "Tennis", "Basketball", "F1", "Badminton", "Swimming",
               "Cycling", "Surfing", "Table tennis", "Golf"],
    "Fitness": ["Fitness", "Gym", "Running", "Yoga", "Wellness", "Pilates", "Martial arts",
                "Hiking", "Dance"],
    "Travel": ["Travel", "Beaches", "Mountains", "Backpacking", "Luxury travel", "Road trips",
               "Solo travel", "City breaks", "Adventure", "Food travel"],
    "Food": ["Food", "Indian food", "Italian food", "Japanese food", "Korean food", "Street food",
             "Fine dining", "Coffee", "Chai", "Desserts", "Cooking"],
    "Technology": ["Technology", "Science", "AI", "Coding", "Gadgets", "Space"],
    "Art": ["Art", "Design", "Theatre", "Painting", "Museums", "Architecture"],
    "Gaming": ["Gaming", "Board games", "Esports", "Console games", "Mobile games"],
    "Photography": ["Photography", "Street photography", "Travel photography", "Film photography",
                    "Videography"],
    "Business": ["Business", "Entrepreneurship", "Startups", "Investing", "Marketing", "Networking"],
    "Lifestyle": ["Fashion", "Reading", "Nightlife", "Nature", "Languages", "Cars", "Pets",
                  "Volunteering", "Festivals"],
}
INTEREST_CATEGORY_OF = {i.lower(): g for g, items in INTEREST_CATALOG.items() for i in items}
ALL_INTERESTS = [i for group in INTEREST_CATALOG.values() for i in group]

LIFESTYLE_OPTIONS = [
    "Early bird", "Night owl", "Homebody", "Always out", "Active lifestyle", "Foodie",
    "Non-smoker", "Social drinker", "Doesn't drink", "Vegetarian", "Vegan", "Pet lover",
    "Frequent traveller", "Career-focused", "Family-oriented", "Spiritual",
]
LANGUAGE_OPTIONS = [
    "English", "Hindi", "Marathi", "Spanish", "French", "German", "Arabic", "Mandarin",
    "Japanese", "Portuguese", "Italian", "Russian", "Tamil", "Bengali", "Urdu", "Korean",
]

DATING_INTENT_OPTIONS = {
    "SERIOUS_RELATIONSHIP": "Serious relationship",
    "DATING": "Dating",
    "MEETING_SOMEONE": "Meeting someone",
    "FRIENDSHIP_FIRST": "Friendship first",
    "CASUAL_SOCIAL": "Casual social connection",
}
DATING_GENDER_OPTIONS = ["WOMAN", "MAN", "NON_BINARY", "PREFER_NOT_TO_SAY"]
DATING_INTERESTED_IN_OPTIONS = ["WOMEN", "MEN", "EVERYONE"]
DATING_VISIBILITY_OPTIONS = ["DATING_MEMBERS", "CONNECTIONS", "HIDDEN"]
RELATIONSHIP_PREFERENCE_OPTIONS = [
    "Monogamy", "Taking it slow", "Open to long distance", "Wants children",
    "Doesn't want children", "Open to relocating", "Values faith", "Shared ambition",
]
DATING_STARTERS_MAX = 3

EXPERIENCE_CATEGORIES = {
    "COFFEE": {"label": "Coffee", "icon": "coffee", "group": "SOCIAL"},
    "DINNER": {"label": "Dinner", "icon": "utensils", "group": "SOCIAL"},
    "MOVIE": {"label": "Movie", "icon": "film", "group": "CULTURE"},
    "MUSIC": {"label": "Music", "icon": "music", "group": "CULTURE"},
    "TRAVEL": {"label": "Travel", "icon": "plane", "group": "TRAVEL"},
    "DRIVE": {"label": "Drive", "icon": "car", "group": "TRAVEL"},
    "CITY_EXPLORE": {"label": "Explore a city", "icon": "map", "group": "TRAVEL"},
    "DIGITAL_ACTIVITY": {"label": "Digital activity", "icon": "gamepad", "group": "DIGITAL"},
    "EVENT": {"label": "Event", "icon": "ticket", "group": "SOCIAL"},
    "CREATIVE": {"label": "Creative activity", "icon": "palette", "group": "CULTURE"},
    # Additive categories for richer experience discovery.
    "SPORTS": {"label": "Sports", "icon": "trophy", "group": "ACTIVE"},
    "FITNESS": {"label": "Fitness", "icon": "dumbbell", "group": "ACTIVE"},
    "OUTDOOR": {"label": "Outdoor", "icon": "mountain", "group": "ACTIVE"},
    "LEARNING": {"label": "Learning", "icon": "book", "group": "CULTURE"},
    "SOCIAL": {"label": "Social meetup", "icon": "users", "group": "SOCIAL"},
}

# Discovery groups shown to people (maps the 12 public categories onto the keys above).
EXPERIENCE_DISCOVERY_GROUPS = {
    "FOOD": {"label": "Food", "categories": ["DINNER"], "interests": ["Food", "Street food", "Fine dining", "Cooking", "Indian food", "Italian food", "Japanese food", "Desserts"]},
    "COFFEE": {"label": "Coffee", "categories": ["COFFEE"], "interests": ["Coffee", "Chai", "Books", "Startups"]},
    "SPORTS": {"label": "Sports", "categories": ["SPORTS", "EVENT"], "interests": ["Cricket", "Football", "Tennis", "Basketball", "F1", "Badminton"]},
    "MOVIES": {"label": "Movies", "categories": ["MOVIE"], "interests": ["Movies", "Bollywood films", "Hollywood films", "Korean dramas", "Sci-fi", "Marvel", "Anime"]},
    "MUSIC": {"label": "Music", "categories": ["MUSIC"], "interests": ["Music", "Live concerts", "Jazz", "Indie", "EDM", "Bollywood music", "K-pop"]},
    "TRAVEL": {"label": "Travel", "categories": ["TRAVEL", "DRIVE", "CITY_EXPLORE"], "interests": ["Travel", "Road trips", "Backpacking", "City breaks", "Beaches", "Mountains"]},
    "FITNESS": {"label": "Fitness", "categories": ["FITNESS"], "interests": ["Fitness", "Gym", "Running", "Yoga", "Cycling", "Swimming"]},
    "ART": {"label": "Art", "categories": ["CREATIVE"], "interests": ["Art", "Photography", "Design", "Theatre", "Dance"]},
    "GAMING": {"label": "Gaming", "categories": ["DIGITAL_ACTIVITY"], "interests": ["Gaming", "Board games", "Anime"]},
    "LEARNING": {"label": "Learning", "categories": ["LEARNING"], "interests": ["Languages", "Science", "Reading", "Tech books", "Philosophy"]},
    "OUTDOOR": {"label": "Outdoor", "categories": ["OUTDOOR"], "interests": ["Hiking", "Nature", "Mountains", "Adventure", "Surfing"]},
    "SOCIAL": {"label": "Social", "categories": ["SOCIAL", "EVENT"], "interests": ["Nightlife", "Festivals", "Volunteering"]},
}
EXPERIENCE_VISIBILITY_OPTIONS = ["PUBLIC", "CONNECTIONS", "INVITE_ONLY"]
EXPERIENCE_INVITE_PERMISSION_OPTIONS = ["ANYONE", "CONNECTIONS_ONLY", "NOBODY"]
DEFAULT_EXPERIENCE_INVITE_PERMISSION = "CONNECTIONS_ONLY"
EXPERIENCE_TITLE_MAX_LENGTH = 90
EXPERIENCE_DESCRIPTION_MAX_LENGTH = 800
EXPERIENCE_CAPACITY_MIN = 2
EXPERIENCE_CAPACITY_MAX = 50
EXPERIENCE_PAGE_SIZE = 12
EXPERIENCE_ACTIVE_LIMIT_PER_HOST = 20

DISCOVERY_PAGE_SIZE = 12
DISCOVERY_SECTION_SIZE = 8
PROFILE_VIEW_NOTIFY_WINDOW_HOURS = 24

# Transparent, modular matching weights (sum = 100). Each signal is explainable.
MATCH_SIGNAL_WEIGHTS = {
    "shared_interests": 30,
    "intent": 20,
    "location": 15,
    "age": 10,
    "lifestyle": 8,
    "languages": 5,
    "mutual_connections": 7,
    "profile_completeness": 5,
}

# Future trust states — the data model exists, no provider is integrated.
VERIFICATION_KINDS = ["EMAIL", "PHONE", "AGE", "IDENTITY", "PROFILE"]

SOCIAL_SAFETY_RATE_LIMITS = {
    "interest": (60, 3600),
    "experience_create": (10, 3600),
    "experience_invite": (40, 3600),
    "reaction": (120, 600),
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


# ---------------------------------------------------------------------------
# Refinement pass — gallery, first date ideas, safety
# ---------------------------------------------------------------------------
PROFILE_PHOTOS_MAX = 6

# First date / experience ideas. `interests` are the shared signals that make an
# idea relevant; ideas are suggestions only and never imply compatibility.
DATE_IDEAS = [
    {"key": "COFFEE", "title": "Coffee & Conversation", "category": "COFFEE",
     "copy": "A simple, low-pressure coffee meetup.",
     "interests": ["Coffee", "Books", "Startups", "Business", "Languages", "Design"],
     "place_types": ["HOSPITALITY", "PUBLIC_PLACE"]},
    {"key": "DINNER", "title": "Dinner", "category": "DINNER",
     "copy": "Choose a restaurant or dining experience together.",
     "interests": ["Food", "Cooking", "Wellness", "Nightlife"],
     "place_types": ["HOSPITALITY", "ENTERTAINMENT"]},
    {"key": "WALK", "title": "Walk & Explore", "category": "CITY_EXPLORE",
     "copy": "Explore a city, a landmark or a neighbourhood.",
     "interests": ["Travel", "Photography", "History", "Architecture", "Hiking", "Design"],
     "place_types": ["LANDMARK", "PARK", "PUBLIC_PLACE"]},
    {"key": "MOVIE", "title": "Movie Night", "category": "MOVIE",
     "copy": "Watch a movie together — then talk about it.",
     "interests": ["Movies", "Anime", "Theatre", "Books"], "place_types": ["ENTERTAINMENT"]},
    {"key": "MUSIC", "title": "Music", "category": "MUSIC",
     "copy": "Attend a music experience or trade playlists.",
     "interests": ["Music", "Dance", "Nightlife"], "place_types": ["ENTERTAINMENT", "EXPERIENCE_LOCATION"]},
    {"key": "TRAVEL", "title": "Travel", "category": "TRAVEL",
     "copy": "Plan a short trip together in the Alexander world.",
     "interests": ["Travel", "Surfing", "Hiking", "Languages", "Photography"],
     "place_types": ["TRANSPORT", "LANDMARK"]},
    {"key": "CREATIVE", "title": "Creative", "category": "CREATIVE",
     "copy": "Art, cooking, photography — make something together.",
     "interests": ["Art", "Cooking", "Photography", "Design", "Fashion"],
     "place_types": ["EXPERIENCE_LOCATION", "SHOPPING"]},
    {"key": "ACTIVITY", "title": "Activity", "category": "EVENT",
     "copy": "Fitness, sport or another shared activity.",
     "interests": ["Fitness", "Football", "Cricket", "Tennis", "Running", "Cycling",
                   "Swimming", "Yoga", "Gaming", "Board games"],
     "place_types": ["PARK", "EXPERIENCE_LOCATION"]},
]

SAFETY_REPORT_CATEGORIES = {
    "HARASSMENT": "Harassment", "SPAM": "Spam", "SCAM": "Scam",
    "IMPERSONATION": "Fake / impersonation", "INAPPROPRIATE_CONTENT": "Inappropriate content",
    "UNWANTED_CONTACT": "Unwanted contact", "SUSPICIOUS_BEHAVIOR": "Suspicious behavior",
    "UNDERAGE": "Possibly under 18", "OTHER": "Other",
}


# ---------------------------------------------------------------------------
# Profile depth — "Get to know me", prompts, daily questions (rules-based, not AI)
# ---------------------------------------------------------------------------
QUICK_ANSWERS_MAX = 6
QUICK_ANSWER_MAX_LENGTH = 120
QUICK_QUESTIONS = {
    "BOOK_CHANGED_ME": "What book changed the way you think?",
    "COMFORT_MOVIE": "Your comfort movie?",
    "FAVOURITE_SPORT": "Your favourite sport?",
    "DREAM_DESTINATION": "Your dream destination?",
    "COFFEE_OR_CHAI": "Coffee or chai?",
    "MOUNTAINS_OR_BEACH": "Mountains or beach?",
    "MORNING_OR_NIGHT": "Early morning or late night?",
    "IDEAL_SUNDAY": "Your ideal Sunday?",
    "PLACE_TO_VISIT": "One place you want to visit?",
    "SKILL_WISH": "One skill you wish you had?",
    "FAVOURITE_ACTOR": "Favourite actor?",
    "FAVOURITE_MOVIE": "Favourite movie?",
    "FAVOURITE_SPORTSPERSON": "Favourite sportsperson?",
    "BEST_FOOD": "Best food you've ever had?",
    "TALK_FOR_HOURS": "What's something you could talk about for hours?",
}
# Questions with a small set of quick choices (free text still allowed).
QUICK_QUESTION_CHOICES = {
    "COFFEE_OR_CHAI": ["Coffee", "Chai", "Both", "Neither"],
    "MOUNTAINS_OR_BEACH": ["Mountains", "Beach", "Both"],
    "MORNING_OR_NIGHT": ["Early morning", "Late night", "Depends on the day"],
}

PROFILE_PROMPTS_MIN = 2
PROFILE_PROMPTS_MAX = 5
PROFILE_PROMPT_MAX_LENGTH = 200
PROFILE_PROMPTS = {
    "PERFECT_DAY": "A perfect day for me is…",
    "MAKE_ME_LAUGH": "The quickest way to make me laugh is…",
    "CANT_LIVE_WITHOUT": "I could never live without…",
    "FRIENDS_DESCRIBE": "My friends would describe me as…",
    "LETS_TALK_ABOUT": "Let's talk about…",
    "NEXT_ADVENTURE": "My next adventure is…",
    "WANT_TO_LEARN": "Something I want to learn…",
    "UNPOPULAR_OPINION": "My unpopular opinion…",
}

# Light, non-sensitive daily questions. Never political, religious or demographic.
DAILY_ANSWER_MAX_LENGTH = 80
DAILY_QUESTIONS = [
    {"key": "BEACH_OR_MOUNTAINS", "question": "Beach or mountains?", "choices": ["Beach", "Mountains", "Both"]},
    {"key": "DREAM_COUNTRY", "question": "Your dream destination?", "choices": ["Japan", "Italy", "Switzerland", "Iceland", "New Zealand", "Peru"]},
    {"key": "REWATCH_MOVIE", "question": "Which kind of movie can you watch again and again?", "choices": ["Comedy", "Romance", "Action", "Sci-fi", "Thriller", "Animated"]},
    {"key": "PRO_SPORT", "question": "What sport would you play professionally?", "choices": ["Cricket", "Football", "Tennis", "F1", "Basketball", "Badminton"]},
    {"key": "FOREVER_FOOD", "question": "What food could you eat forever?", "choices": ["Biryani", "Pizza", "Sushi", "Street food", "Pasta", "Tacos"]},
    {"key": "MOVE_TOMORROW", "question": "Which city would you move to tomorrow?", "choices": ["Mumbai", "Pune", "Dubai", "London", "New York", "Tokyo"]},
    {"key": "COFFEE_OR_CHAI", "question": "Coffee or chai?", "choices": ["Coffee", "Chai", "Both"]},
    {"key": "WEEKEND_STYLE", "question": "Your ideal weekend?", "choices": ["Outdoors", "Brunch with friends", "At home with a book", "Road trip", "Out all night"]},
    {"key": "SUPERPOWER_SKILL", "question": "One skill you'd learn instantly?", "choices": ["A new language", "An instrument", "Cooking", "Painting", "Dancing", "Coding"]},
    {"key": "MORNING_OR_NIGHT", "question": "Early bird or night owl?", "choices": ["Early bird", "Night owl"]},
    {"key": "TRAVEL_STYLE", "question": "How do you like to travel?", "choices": ["Backpacking", "Luxury", "Road trips", "Solo", "With friends"]},
    {"key": "CONCERT_OR_MATCH", "question": "Live concert or live match?", "choices": ["Concert", "Match", "Both"]},
    {"key": "BOOK_OR_FILM", "question": "Read the book or watch the film?", "choices": ["Book first", "Film first", "Just the film"]},
    {"key": "FIRST_MEETUP", "question": "Best first meetup?", "choices": ["Coffee", "A walk", "Dinner", "An activity", "A museum"]},
    # Light, free-text conversation starters (no choices) — never assessments.
    {"key": "FAVOURITE_MOVIE", "question": "Favourite movie?", "choices": []},
    {"key": "FAVOURITE_SPORT", "question": "Favourite sport?", "choices": ["Cricket", "Football", "Tennis", "Badminton", "F1", "Running"]},
    {"key": "FAVOURITE_BOOK", "question": "Favourite book?", "choices": []},
    {"key": "BEST_CITY_VISITED", "question": "Best city you've visited?", "choices": []},
    {"key": "PERFECT_SUNDAY", "question": "What would your perfect Sunday look like?", "choices": ["Slow brunch", "Outdoors", "Sport", "Book & coffee", "Exploring the city", "Family time"]},
]

# Weekly discovery themes (rotate by ISO week). Descriptive only.
WEEKLY_THEMES = [
    {"key": "COFFEE_WEEK", "title": "Coffee week", "copy": "Find someone for a relaxed coffee conversation.", "interests": ["Coffee", "Chai", "Books"], "group": "COFFEE"},
    {"key": "SPORTS_WEEK", "title": "Sports week", "copy": "Meet people for a match, a run or a game.", "interests": ["Cricket", "Football", "Running", "Tennis", "Badminton"], "group": "SPORTS"},
    {"key": "FOOD_WEEK", "title": "Food week", "copy": "Street food, fine dining or cooking together.", "interests": ["Food", "Street food", "Cooking", "Fine dining"], "group": "FOOD"},
    {"key": "TRAVEL_WEEK", "title": "Travel week", "copy": "Find travel friends and swap favourite places.", "interests": ["Travel", "Backpacking", "Road trips", "Solo travel"], "group": "TRAVEL"},
    {"key": "CULTURE_WEEK", "title": "Movies & music week", "copy": "People who love the same films and sounds.", "interests": ["Movies", "Music", "Live concerts", "Bollywood films"], "group": "MOVIES"},
    {"key": "BOOKS_WEEK", "title": "Books week", "copy": "Readers, book clubs and long conversations.", "interests": ["Books", "Fiction", "Reading", "Philosophy"], "group": "LEARNING"},
]

# ---------------------------------------------------------------------------
# Approximate location directory (city-level centres only — never a user's position)
# ---------------------------------------------------------------------------
LOCATION_DIRECTORY = [
    {"country": "India", "aliases": ["in", "bharat"], "regions": [
        {"region": "Maharashtra", "cities": [["Mumbai", 19.08, 72.88, ["bombay", "bandra", "navi mumbai", "thane"]], ["Pune", 18.52, 73.86, []], ["Nagpur", 21.15, 79.09, []], ["Nashik", 20.0, 73.79, []]]},
        {"region": "Karnataka", "cities": [["Bengaluru", 12.97, 77.59, ["bangalore"]], ["Mysuru", 12.3, 76.64, ["mysore"]]]},
        {"region": "Delhi NCR", "cities": [["New Delhi", 28.61, 77.21, ["delhi"]], ["Gurugram", 28.46, 77.03, ["gurgaon"]], ["Noida", 28.54, 77.39, []]]},
        {"region": "Tamil Nadu", "cities": [["Chennai", 13.08, 80.27, ["madras"]]]},
        {"region": "Telangana", "cities": [["Hyderabad", 17.39, 78.49, []]]},
        {"region": "West Bengal", "cities": [["Kolkata", 22.57, 88.36, ["calcutta"]]]},
        {"region": "Goa", "cities": [["Goa", 15.5, 73.83, ["panaji", "panjim"]]]},
        {"region": "Gujarat", "cities": [["Ahmedabad", 23.02, 72.57, []]]},
        {"region": "Rajasthan", "cities": [["Jaipur", 26.91, 75.79, []]]},
    ]},
    {"country": "UAE", "aliases": ["united arab emirates", "ae", "emirates"], "regions": [
        {"region": "Dubai", "cities": [["Dubai", 25.2, 55.27, []]]},
        {"region": "Abu Dhabi", "cities": [["Abu Dhabi", 24.45, 54.38, []]]},
        {"region": "Sharjah", "cities": [["Sharjah", 25.35, 55.42, []]]},
    ]},
    {"country": "UK", "aliases": ["united kingdom", "england", "great britain", "gb"], "regions": [
        {"region": "England", "cities": [["London", 51.51, -0.13, []], ["Manchester", 53.48, -2.24, []], ["Birmingham", 52.49, -1.89, []]]},
        {"region": "Scotland", "cities": [["Edinburgh", 55.95, -3.19, []]]},
    ]},
    {"country": "USA", "aliases": ["united states", "us", "america"], "regions": [
        {"region": "New York", "cities": [["New York", 40.71, -74.01, ["nyc", "brooklyn", "manhattan"]]]},
        {"region": "California", "cities": [["San Francisco", 37.77, -122.42, ["sf"]], ["Los Angeles", 34.05, -118.24, ["la"]]]},
    ]},
    {"country": "Singapore", "aliases": ["sg"], "regions": [{"region": "Singapore", "cities": [["Singapore", 1.35, 103.82, []]]}]},
    {"country": "France", "aliases": ["fr"], "regions": [{"region": "Île-de-France", "cities": [["Paris", 48.86, 2.35, []]]}]},
    {"country": "Japan", "aliases": ["jp"], "regions": [{"region": "Tokyo", "cities": [["Tokyo", 35.68, 139.69, []]]}]},
]
DISTANCE_KM_OPTIONS = [25, 50, 100]

# Public city hubs (SEO pages). Only cities with enough genuine content are listed.
PUBLIC_CITY_HUBS = {
    "pune": {"name": "Pune", "country": "India", "region": "Maharashtra", "world_code": "PNQ"},
    "mumbai": {"name": "Mumbai", "country": "India", "region": "Maharashtra", "world_code": "BOM"},
    "dubai": {"name": "Dubai", "country": "UAE", "region": "Dubai", "world_code": "DXB"},
    "london": {"name": "London", "country": "UK", "region": "England", "world_code": "LON"},
}
