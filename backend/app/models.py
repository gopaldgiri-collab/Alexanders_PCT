"""Domain models. Internal identity is an immutable UUID stored as Mongo `_id`."""
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .config import (
    BUSINESS_DESCRIPTION_MAX_LENGTH,
    BUSINESS_NAME_MAX_LENGTH,
    BUSINESS_NAME_MIN_LENGTH,
    BUSINESS_SHORT_NAME_MAX_LENGTH,
    BUSINESS_STORY_MAX_LENGTH,
    BUSINESS_TAGLINE_MAX_LENGTH,
    CAREER_TITLE_MAX_LENGTH,
    CONNECTION_REQUEST_MESSAGE_MAX_LENGTH,
    DIGITAL_TITLE_MAX_LENGTH,
    FEATURED_ASSETS_MAX,
    MESSAGE_MAX_LENGTH,
    MIN_PASSWORD_LENGTH,
    PRODUCT_DESCRIPTION_MAX_LENGTH,
    PRODUCT_TITLE_MAX_LENGTH,
    PROFILE_BIO_MAX_LENGTH,
    WORK_DESCRIPTION_MAX_LENGTH,
    WORK_MAX_DURATION_DAYS,
    WORK_REVIEW_COMMENT_MAX_LENGTH,
    WORK_SUBMISSION_MAX_LENGTH,
    WORK_TITLE_MAX_LENGTH,
)


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AccountStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    DISABLED = "DISABLED"


class Role(str, Enum):
    PLAYER = "PLAYER"
    ADMIN = "ADMIN"


class OnboardingStatus(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class AuthProvider(str, Enum):
    PASSWORD = "PASSWORD"
    GOOGLE = "GOOGLE"


class BaseDocument(BaseModel):
    """Maps Mongo `_id` <-> `id` and keeps documents JSON-serializable."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True, use_enum_values=True)

    id: str = Field(default_factory=new_id, alias="_id")
    created_at: str = Field(default_factory=utcnow_iso)
    updated_at: str = Field(default_factory=utcnow_iso)

    def to_mongo(self) -> dict:
        doc = self.model_dump(by_alias=True)
        return doc

    @classmethod
    def from_mongo(cls, doc: dict):
        if doc is None:
            return None
        return cls(**doc)


class User(BaseDocument):
    email: Optional[str] = None
    password_hash: Optional[str] = None
    auth_providers: list[str] = Field(default_factory=lambda: [AuthProvider.PASSWORD.value])
    google_id: Optional[str] = None
    status: str = AccountStatus.ACTIVE.value
    email_verified: bool = False
    role: str = Role.PLAYER.value
    onboarding_status: str = OnboardingStatus.NOT_STARTED.value
    last_login_at: Optional[str] = None
    token_version: int = 1


class AlexanderIdentity(BaseDocument):
    user_id: str
    alexander_id: str
    reputation: int = 0
    achievements: list[dict] = Field(default_factory=list)
    tagline: Optional[str] = None
    country: Optional[str] = None
    renamed_at: Optional[str] = None  # reserved for a future controlled rename mechanism


class Avatar(BaseDocument):
    user_id: str
    source: str = "PRESET"  # PRESET | UPLOAD
    preset_id: Optional[str] = None
    image_url: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    # reserved extension points for later phases
    items: list[dict] = Field(default_factory=list)


class WalletStatus(str, Enum):
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"
    CLOSED = "CLOSED"


class Wallet(BaseDocument):
    user_id: str
    currency: str = "ALEX"
    # Exact integer digit strings — never floating point.
    available: str = "0"
    locked: str = "0"
    balance: str = "0"  # denormalized total (available + locked)
    status: str = WalletStatus.ACTIVE.value
    initialized_at: Optional[str] = None

    @property
    def total(self) -> str:
        return str(int(self.available) + int(self.locked))


class TransactionType(str, Enum):
    # Phase 2 — implemented
    INITIAL_ALLOCATION = "INITIAL_ALLOCATION"
    CREDIT = "CREDIT"
    DEBIT = "DEBIT"
    TRANSFER = "TRANSFER"
    REVERSAL = "REVERSAL"
    LOCK = "LOCK"
    UNLOCK = "UNLOCK"
    # Reserved for later phases — architecture only, no business logic yet.
    MARKETPLACE_PURCHASE = "MARKETPLACE_PURCHASE"
    MARKETPLACE_SALE = "MARKETPLACE_SALE"
    # Phase 6 — digital work, creation and controlled system rewards.
    WORK_PAYMENT = "WORK_PAYMENT"
    WORK_EARNING = "WORK_EARNING"
    DIGITAL_PRODUCT_PURCHASE = "DIGITAL_PRODUCT_PURCHASE"
    DIGITAL_PRODUCT_SALE = "DIGITAL_PRODUCT_SALE"
    CHALLENGE_REWARD = "CHALLENGE_REWARD"
    SALARY = "SALARY"
    CREATOR_REVENUE = "CREATOR_REVENUE"
    BUSINESS_REVENUE = "BUSINESS_REVENUE"
    ADVERTISING = "ADVERTISING"
    SPONSORSHIP = "SPONSORSHIP"
    REFUND = "REFUND"
    AUCTION = "AUCTION"
    PROPERTY_PURCHASE = "PROPERTY_PURCHASE"
    VEHICLE_PURCHASE = "VEHICLE_PURCHASE"


class TransactionStatus(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class LedgerDirection(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


class Transaction(BaseDocument):
    """Immutable once COMPLETED. Corrections are made with a REVERSAL transaction."""

    idempotency_key: str
    currency: str = "ALEX"
    amount: str
    transaction_type: str
    status: str = TransactionStatus.PENDING.value
    sender_user_id: Optional[str] = None
    sender_wallet_id: Optional[str] = None
    sender_alexander_id: Optional[str] = None
    receiver_user_id: Optional[str] = None
    receiver_wallet_id: Optional[str] = None
    receiver_alexander_id: Optional[str] = None
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    description: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    completed_at: Optional[str] = None
    failure_reason: Optional[str] = None
    reverses_transaction_id: Optional[str] = None


class LedgerEntry(BaseDocument):
    """Double-entry record used for reconciliation. Append-only."""

    transaction_id: str
    wallet_id: str
    user_id: str
    direction: str
    amount: str
    balance_after: str
    currency: str = "ALEX"
    transaction_type: str
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Phase 3 — Universal Asset Engine
# ---------------------------------------------------------------------------

class AssetStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    LISTED = "LISTED"
    LOCKED = "LOCKED"
    SOLD = "SOLD"
    UNLISTED = "UNLISTED"
    SUSPENDED = "SUSPENDED"
    RETIRED = "RETIRED"


class AssetVisibility(str, Enum):
    PUBLIC = "PUBLIC"
    PRIVATE = "PRIVATE"
    UNLISTED = "UNLISTED"


class Location(BaseDocument):
    slug: str
    city: str
    region: Optional[str] = None
    country: str
    district: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class Asset(BaseDocument):
    asset_code: str
    category: str
    asset_type: str
    name: str
    description: Optional[str] = None
    location_id: Optional[str] = None
    location: dict = Field(default_factory=dict)
    # Exact integer digit strings — the economy never uses floating point.
    base_value: str
    current_value: str
    acquisition_price: Optional[str] = None
    minimum_resale_price: str
    status: str = AssetStatus.AVAILABLE.value
    visibility: str = AssetVisibility.PUBLIC.value
    owner_user_id: Optional[str] = None  # None = unowned primary-market asset
    media: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)
    transfer_count: int = 0
    locked_by_order_id: Optional[str] = None
    seed_key: Optional[str] = None


class OwnershipStatus(str, Enum):
    ACTIVE = "ACTIVE"
    ENDED = "ENDED"


class Ownership(BaseDocument):
    """One record per ownership period. The full set is the ownership history."""

    asset_id: str
    asset_code: str
    owner_user_id: str
    owner_alexander_id: Optional[str] = None
    previous_owner_user_id: Optional[str] = None
    previous_owner_alexander_id: Optional[str] = None
    status: str = OwnershipStatus.ACTIVE.value
    transfer_number: int = 1
    acquisition_price: str
    acquisition_transaction_id: Optional[str] = None
    order_id: Optional[str] = None
    acquisition_type: str = "MARKETPLACE_PURCHASE"
    started_at: str = Field(default_factory=utcnow_iso)
    ended_at: Optional[str] = None


class ListingStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SOLD = "SOLD"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    SUSPENDED = "SUSPENDED"


class Listing(BaseDocument):
    asset_id: str
    asset_code: str
    seller_user_id: Optional[str] = None  # None = Alexander primary market
    seller_alexander_id: Optional[str] = None
    price: str
    minimum_price: str
    currency: str = "ALEX"
    status: str = ListingStatus.ACTIVE.value
    expires_at: Optional[str] = None
    order_id: Optional[str] = None
    locked_by_order_id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class Order(BaseDocument):
    idempotency_key: str
    listing_id: str
    asset_id: str
    asset_code: str
    buyer_user_id: str
    buyer_alexander_id: Optional[str] = None
    seller_user_id: Optional[str] = None
    seller_alexander_id: Optional[str] = None
    price: str
    currency: str = "ALEX"
    status: str = OrderStatus.PENDING.value
    purchase_transaction_id: Optional[str] = None
    sale_transaction_id: Optional[str] = None
    ownership_id: Optional[str] = None
    completed_at: Optional[str] = None
    failure_reason: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class Onboarding(BaseDocument):
    user_id: str
    status: str = OnboardingStatus.NOT_STARTED.value
    steps: dict = Field(
        default_factory=lambda: {
            "identity": False,
            "profile": False,
            "avatar": False,
            "initialized": False,
        }
    )
    completed_at: Optional[str] = None


class AlexAllocation(BaseDocument):
    user_id: str
    amount: str
    currency: str = "ALEX"
    allocation_type: str = "INITIAL_PLAYER_ALLOCATION"
    reason: str = "Phase 1 initial player allocation"


class AuditLog(BaseDocument):
    action: str
    actor_user_id: Optional[str] = None
    target_user_id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    ip: Optional[str] = None


class UserSettings(BaseDocument):
    user_id: str
    profile_public: bool = True
    show_balance_publicly: bool = False
    show_join_date: bool = True
    # ----- Phase 5 social privacy (extends the existing settings document) -----
    profile_visibility: str = "PUBLIC"
    discoverable: bool = True
    show_current_city: bool = True
    show_online_status: bool = True
    allow_connection_requests: str = "ANYONE"
    allow_messages_from: str = "CONNECTIONS_ONLY"
    show_asset_showcase: bool = True
    show_badges: bool = True
    # Visited locations are private by default.
    show_visited_locations: bool = False
    show_activity: bool = True
    show_connection_counts: bool = True
    # ----- Social discovery privacy (additive) -----
    show_age: bool = True
    show_location: bool = True
    allow_experience_invites_from: str = "CONNECTIONS_ONLY"
    record_profile_views: bool = True
    show_experiences: bool = True


# ---------- Request payloads ----------

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def strong_enough(cls, v: str) -> str:
        if len(v) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if v.lower() == v or v.upper() == v:
            raise ValueError("Password must contain both uppercase and lowercase letters.")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one number.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class GoogleSessionRequest(BaseModel):
    session_id: str = Field(min_length=8, max_length=512)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(RegisterRequest):
    email: Optional[EmailStr] = None
    token: str = Field(min_length=10, max_length=512)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def strong_enough(cls, v: str) -> str:
        return RegisterRequest.strong_enough(v)


class ProfileUpdateRequest(BaseModel):
    tagline: Optional[str] = Field(default=None, max_length=140)
    country: Optional[str] = Field(default=None, max_length=56)


class AvatarUpdateRequest(BaseModel):
    preset_id: Optional[str] = None
    media_path: Optional[str] = None


class SettingsUpdateRequest(BaseModel):
    profile_public: Optional[bool] = None
    show_balance_publicly: Optional[bool] = None
    show_join_date: Optional[bool] = None
    # ----- Phase 5 social privacy -----
    profile_visibility: Optional[str] = None
    discoverable: Optional[bool] = None
    show_current_city: Optional[bool] = None
    show_online_status: Optional[bool] = None
    allow_connection_requests: Optional[str] = None
    allow_messages_from: Optional[str] = None
    show_asset_showcase: Optional[bool] = None
    show_badges: Optional[bool] = None
    show_visited_locations: Optional[bool] = None
    show_activity: Optional[bool] = None
    show_connection_counts: Optional[bool] = None
    # ----- Social discovery privacy -----
    show_age: Optional[bool] = None
    show_location: Optional[bool] = None
    allow_experience_invites_from: Optional[str] = None
    record_profile_views: Optional[bool] = None
    show_experiences: Optional[bool] = None

    @field_validator("allow_experience_invites_from")
    @classmethod
    def valid_invite_permission(cls, v):
        from .config import EXPERIENCE_INVITE_PERMISSION_OPTIONS
        if v is not None and v not in EXPERIENCE_INVITE_PERMISSION_OPTIONS:
            raise ValueError("Choose a valid invitation permission.")
        return v

    @field_validator("profile_visibility")
    @classmethod
    def valid_visibility(cls, v):
        from .config import PROFILE_VISIBILITY_OPTIONS
        if v is not None and v not in PROFILE_VISIBILITY_OPTIONS:
            raise ValueError("Choose a valid profile visibility.")
        return v

    @field_validator("allow_connection_requests")
    @classmethod
    def valid_connection_permission(cls, v):
        from .config import CONNECTION_PERMISSION_OPTIONS
        if v is not None and v not in CONNECTION_PERMISSION_OPTIONS:
            raise ValueError("Choose a valid connection permission.")
        return v

    @field_validator("allow_messages_from")
    @classmethod
    def valid_message_permission(cls, v):
        from .config import MESSAGE_PERMISSION_OPTIONS
        if v is not None and v not in MESSAGE_PERMISSION_OPTIONS:
            raise ValueError("Choose a valid message permission.")
        return v


class AccountStatusUpdateRequest(BaseModel):
    status: AccountStatus


def digits_only(value):
    """Normalises a client-supplied ALEX amount string. Never a float."""
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return value.replace(",", "").replace(" ", "").strip()
    return value


class TransferRequest(BaseModel):
    recipient_alexander_id: str = Field(min_length=3, max_length=64)
    amount: str = Field(min_length=1, max_length=40)
    message: Optional[str] = Field(default=None, max_length=140)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)

    @field_validator("amount", mode="before")
    @classmethod
    def as_digits(cls, v):
        if isinstance(v, int):
            return str(v)
        if isinstance(v, str):
            return v.replace(",", "").replace(" ", "").strip()
        raise ValueError("Enter a whole ALEX amount greater than zero.")


class CreateListingRequest(BaseModel):
    asset_id: str = Field(min_length=8, max_length=64)
    price: str = Field(min_length=1, max_length=40)
    expires_at: Optional[str] = None

    @field_validator("price", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v)


class UpdateListingPriceRequest(BaseModel):
    price: str = Field(min_length=1, max_length=40)

    @field_validator("price", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v)


class PurchaseRequest(BaseModel):
    listing_id: str = Field(min_length=8, max_length=64)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


# ---------------------------------------------------------------------------
# Phase 4 — digital world entities
# ---------------------------------------------------------------------------

class WorldStatus(str, Enum):
    ACTIVE = "ACTIVE"
    COMING_SOON = "COMING_SOON"
    SUSPENDED = "SUSPENDED"
    ARCHIVED = "ARCHIVED"


class WorldEntity(BaseDocument):
    """Shared shape for every level of the world hierarchy."""

    code: str
    name: str
    description: Optional[str] = None
    status: str = WorldStatus.ACTIVE.value
    media: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class Country(WorldEntity):
    country_code: str
    world_code: str = "WORLD-ALEXANDER"


class Region(WorldEntity):
    country_id: str
    kind: str = "REGION"  # state, province, emirate, county, territory…


class City(WorldEntity):
    country_id: str
    region_id: Optional[str] = None
    city_code: str
    timezone: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class District(WorldEntity):
    country_id: str
    city_id: str


class Place(WorldEntity):
    country_id: str
    city_id: str
    district_id: Optional[str] = None
    place_type: str = "PUBLIC_PLACE"


class Building(WorldEntity):
    country_id: str
    city_id: str
    district_id: Optional[str] = None
    place_id: Optional[str] = None


class CitizenWorld(BaseDocument):
    """Authoritative server-side world state for one citizen."""

    user_id: str
    current_country_id: Optional[str] = None
    current_city_id: Optional[str] = None
    current_district_id: Optional[str] = None
    current_place_id: Optional[str] = None
    current_building_id: Optional[str] = None
    presence: str = "IN_CITY"
    location_visibility: str = "PRIVATE"
    home_asset_id: Optional[str] = None
    home_city_id: Optional[str] = None
    home_set_at: Optional[str] = None
    arrived_at: Optional[str] = None


class TravelStatus(str, Enum):
    PLANNED = "PLANNED"
    IN_TRANSIT = "IN_TRANSIT"
    ARRIVED = "ARRIVED"
    CANCELLED = "CANCELLED"


class Travel(BaseDocument):
    user_id: str
    origin_city_id: Optional[str] = None
    origin_city_name: Optional[str] = None
    destination_city_id: str
    destination_city_name: Optional[str] = None
    status: str = TravelStatus.PLANNED.value
    travel_method: str = "DIGITAL_TRANSIT"
    departed_at: Optional[str] = None
    arrived_at: Optional[str] = None


class Visit(BaseDocument):
    user_id: str
    city_id: str
    city_name: Optional[str] = None
    country_id: Optional[str] = None
    country_name: Optional[str] = None
    first_visited_at: str = Field(default_factory=utcnow_iso)
    last_visited_at: str = Field(default_factory=utcnow_iso)
    visit_count: int = 1


class SetHomeRequest(BaseModel):
    asset_id: str = Field(min_length=8, max_length=64)


class TravelRequest(BaseModel):
    destination_city_id: str = Field(min_length=2, max_length=64)


class LocationVisibilityRequest(BaseModel):
    location_visibility: str = Field(pattern="^(PRIVATE|FRIENDS_ONLY|PUBLIC)$")


# ---------------------------------------------------------------------------
# Phase 5 — digital society, citizen interaction and social life
#
# Nothing here stores money, ownership, location or identity: those remain
# owned by the Phase 1–4 systems and are always read from them.
# ---------------------------------------------------------------------------

class ProfileVisibility(str, Enum):
    PUBLIC = "PUBLIC"
    LIMITED = "LIMITED"
    PRIVATE = "PRIVATE"


class CitizenProfile(BaseDocument):
    """Citizen-authored public profile content plus derived presence timestamp."""

    user_id: str
    digital_title: Optional[str] = None
    bio: Optional[str] = None
    # Ownership is never stored here — these ids are filtered against live ownership.
    featured_asset_ids: list[str] = Field(default_factory=list)
    last_seen_at: Optional[str] = None
    # ----- Social identity (additive; people-first profile) -----
    # Date of birth is PRIVATE: only the derived age is ever exposed, and only
    # when `show_age` allows it.
    birth_date: Optional[str] = None
    home_city: Optional[str] = None       # general location only — never precise
    home_country: Optional[str] = None
    languages: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    looking_for: list[str] = Field(default_factory=list)
    personality: Optional[str] = None
    lifestyle_tags: list[str] = Field(default_factory=list)
    occupation: Optional[str] = None
    education: Optional[str] = None
    travel_interests: list[str] = Field(default_factory=list)
    # Profile gallery: [{photo_id, media_path, created_at}] — order is display order.
    # The primary photo is the avatar (existing avatar URL functionality unchanged).
    photos: list[dict] = Field(default_factory=list)
    # ----- Profile depth (additive) -----
    # "Get to know me": [{key, answer}] (config.QUICK_QUESTIONS); prompts: [{key, answer}]
    quick_answers: list[dict] = Field(default_factory=list)
    prompts: list[dict] = Field(default_factory=list)
    # Geographic / cultural discovery — voluntary, general, never precise.
    home_region: Optional[str] = None
    nationality: Optional[str] = None
    places_lived: list[str] = Field(default_factory=list)
    places_visited: list[str] = Field(default_factory=list)
    want_to_visit: list[str] = Field(default_factory=list)


class RelationshipKind(str, Enum):
    FOLLOW = "FOLLOW"
    CONNECTION = "CONNECTION"
    BLOCK = "BLOCK"
    # Dating layer on the same graph: INTEREST (one-way) -> mutual = MATCHED.
    INTEREST = "INTEREST"
    PASS = "PASS"            # "not now" — hides someone from the viewer's discovery


class RelationshipStatus(str, Enum):
    ACTIVE = "ACTIVE"        # FOLLOW / BLOCK
    PENDING = "PENDING"      # CONNECTION requested
    ACCEPTED = "ACCEPTED"    # CONNECTION mutual
    DECLINED = "DECLINED"
    CANCELLED = "CANCELLED"
    REMOVED = "REMOVED"


def pair_key(user_a: str, user_b: str) -> str:
    """Order-independent key so one pair can only hold one connection record."""
    return "|".join(sorted([user_a, user_b]))


class Relationship(BaseDocument):
    """One reusable relationship system for FOLLOW, CONNECTION and BLOCK."""

    kind: str
    actor_user_id: str
    target_user_id: str
    status: str = RelationshipStatus.ACTIVE.value
    # Only set for CONNECTION — enforces a single connection record per pair.
    pair: Optional[str] = None
    request_message: Optional[str] = None
    responded_at: Optional[str] = None
    ended_at: Optional[str] = None


class ConversationStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RESTRICTED = "RESTRICTED"
    ARCHIVED = "ARCHIVED"


class Conversation(BaseDocument):
    participant_user_ids: list[str] = Field(default_factory=list)
    pair: str
    status: str = ConversationStatus.ACTIVE.value
    message_count: int = 0
    last_message_at: Optional[str] = None
    last_message_preview: Optional[str] = None
    last_message_sender_id: Optional[str] = None


class MessageStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DELETED = "DELETED"      # soft deletion — moderation references survive


class Message(BaseDocument):
    conversation_id: str
    sender_user_id: str
    content: str
    status: str = MessageStatus.ACTIVE.value
    client_reference: Optional[str] = None  # idempotency for accidental duplicates
    edited_at: Optional[str] = None
    deleted_at: Optional[str] = None


class ConversationReadState(BaseDocument):
    conversation_id: str
    user_id: str
    last_read_at: Optional[str] = None
    last_read_message_id: Optional[str] = None


class NotificationType(str, Enum):
    CONNECTION_REQUEST = "CONNECTION_REQUEST"
    CONNECTION_ACCEPTED = "CONNECTION_ACCEPTED"
    NEW_FOLLOWER = "NEW_FOLLOWER"
    NEW_MESSAGE = "NEW_MESSAGE"
    BADGE_EARNED = "BADGE_EARNED"
    REPORT_UPDATE = "REPORT_UPDATE"
    SYSTEM = "SYSTEM"
    PROFILE_VIEWED = "PROFILE_VIEWED"
    PROFILE_LIKED = "PROFILE_LIKED"
    MATCHED = "MATCHED"
    EXPERIENCE_INVITE = "EXPERIENCE_INVITE"
    EXPERIENCE_JOINED = "EXPERIENCE_JOINED"
    EXPERIENCE_ACCEPTED = "EXPERIENCE_ACCEPTED"
    EXPERIENCE_MESSAGE = "EXPERIENCE_MESSAGE"
    EXPERIENCE_UPDATE = "EXPERIENCE_UPDATE"


class Notification(BaseDocument):
    recipient_user_id: str
    notification_type: str
    actor_user_id: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[str] = None
    message: Optional[str] = None
    read: bool = False
    read_at: Optional[str] = None
    # Unique logical event reference — prevents duplicate notifications.
    event_key: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class ActivityType(str, Enum):
    CITIZEN_JOINED = "CITIZEN_JOINED"
    CITY_VISITED = "CITY_VISITED"
    TRAVEL_COMPLETED = "TRAVEL_COMPLETED"
    HOME_ESTABLISHED = "HOME_ESTABLISHED"
    ASSET_ACQUIRED = "ASSET_ACQUIRED"
    BADGE_EARNED = "BADGE_EARNED"


class ActivityVisibility(str, Enum):
    PUBLIC = "PUBLIC"
    CONNECTIONS = "CONNECTIONS"
    PRIVATE = "PRIVATE"


class ActivityEvent(BaseDocument):
    actor_user_id: str
    event_type: str
    target_type: Optional[str] = None
    target_id: Optional[str] = None
    visibility: str = ActivityVisibility.PUBLIC.value
    message: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class ReportTargetType(str, Enum):
    CITIZEN = "CITIZEN"
    PROFILE = "PROFILE"
    MESSAGE = "MESSAGE"
    ACTIVITY = "ACTIVITY"
    # Phase 7 (additive) — fictional digital businesses are reportable too.
    BUSINESS = "BUSINESS"
    # Social discovery pivot (additive)
    EXPERIENCE = "EXPERIENCE"
    DATING_PROFILE = "DATING_PROFILE"


class ReportReason(str, Enum):
    SPAM = "SPAM"
    HARASSMENT = "HARASSMENT"
    IMPERSONATION = "IMPERSONATION"
    SCAM = "SCAM"
    INAPPROPRIATE_CONTENT = "INAPPROPRIATE_CONTENT"
    UNWANTED_CONTACT = "UNWANTED_CONTACT"
    SUSPICIOUS_BEHAVIOR = "SUSPICIOUS_BEHAVIOR"
    UNDERAGE = "UNDERAGE"
    OTHER = "OTHER"


class ReportStatus(str, Enum):
    OPEN = "OPEN"
    UNDER_REVIEW = "UNDER_REVIEW"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"


class Report(BaseDocument):
    reporter_user_id: str
    reported_user_id: Optional[str] = None
    target_type: str = ReportTargetType.CITIZEN.value
    target_id: Optional[str] = None
    reason: str = ReportReason.OTHER.value
    description: Optional[str] = None
    status: str = ReportStatus.OPEN.value
    handled_by_user_id: Optional[str] = None
    resolution_note: Optional[str] = None
    resolved_at: Optional[str] = None


class CitizenBadge(BaseDocument):
    """System-awarded only. Derived from authoritative Phase 1–4 data."""

    user_id: str
    badge_code: str
    awarded_at: str = Field(default_factory=utcnow_iso)
    metadata: dict = Field(default_factory=dict)


# ---------- Phase 5 request payloads ----------

class SocialProfileUpdateRequest(BaseModel):
    digital_title: Optional[str] = Field(default=None, max_length=DIGITAL_TITLE_MAX_LENGTH)
    bio: Optional[str] = Field(default=None, max_length=PROFILE_BIO_MAX_LENGTH)
    featured_asset_ids: Optional[list[str]] = None

    @field_validator("featured_asset_ids")
    @classmethod
    def limit_featured(cls, v):
        if v is None:
            return v
        cleaned = [x.strip() for x in v if isinstance(x, str) and x.strip()]
        if len(cleaned) > FEATURED_ASSETS_MAX:
            raise ValueError(f"You can feature up to {FEATURED_ASSETS_MAX} holdings.")
        return list(dict.fromkeys(cleaned))


class CitizenTargetRequest(BaseModel):
    alexander_id: str = Field(min_length=3, max_length=64)


class ConnectionRequestPayload(CitizenTargetRequest):
    message: Optional[str] = Field(
        default=None, max_length=CONNECTION_REQUEST_MESSAGE_MAX_LENGTH
    )


class SendMessageRequest(BaseModel):
    """Sender identity is NEVER taken from the client — only the recipient is."""

    alexander_id: Optional[str] = Field(default=None, max_length=64)
    conversation_id: Optional[str] = Field(default=None, max_length=64)
    content: str = Field(min_length=1, max_length=MESSAGE_MAX_LENGTH)
    client_reference: Optional[str] = Field(default=None, max_length=128)


class CreateReportRequest(BaseModel):
    target_type: ReportTargetType = ReportTargetType.CITIZEN
    alexander_id: Optional[str] = Field(default=None, max_length=64)
    target_id: Optional[str] = Field(default=None, max_length=64)
    reason: ReportReason = ReportReason.OTHER
    description: Optional[str] = Field(default=None, max_length=1000)


class ReportStatusUpdateRequest(BaseModel):
    status: ReportStatus
    resolution_note: Optional[str] = Field(default=None, max_length=500)


# ---------------------------------------------------------------------------
# Phase 6 — digital work, skills, earning and creation
#
# No balance, ledger, ownership, world or identity data is stored here: ALEX
# always moves through the Phase 2 economy service.
# ---------------------------------------------------------------------------

class CareerProfile(BaseDocument):
    user_id: str
    title: Optional[str] = None
    total_xp: int = 0
    career_level: int = 1
    work_completed: int = 0
    work_cancelled: int = 0
    lifetime_earnings: str = "0"       # mirror of settled WORK/PRODUCT credits
    creator_earnings: str = "0"
    products_published: int = 0
    rating_total: int = 0
    rating_count: int = 0
    show_career: bool = True
    show_skills: bool = True
    show_work_history: bool = True
    show_products: bool = True
    show_earnings: bool = False        # earnings are private by default
    show_on_leaderboard: bool = True


class CitizenSkill(BaseDocument):
    user_id: str
    skill_code: str
    category: str
    xp: int = 0
    level: int = 1


class WorkListing(BaseDocument):
    employer_user_id: str
    employer_alexander_id: Optional[str] = None
    # Phase 7 (additive): a listing may be backed by a business. Existing
    # citizen listings keep employer_type CITIZEN and behave exactly as before.
    employer_type: str = "CITIZEN"
    employer_business_id: Optional[str] = None
    employer_business_code: Optional[str] = None
    employer_display: Optional[str] = None
    # Account that funds escrow and payment: the business treasury when the
    # employer is a business, otherwise the employing citizen.
    payer_account_id: Optional[str] = None
    salary_period: Optional[str] = None
    work_type: str = "TASK"
    title: str
    description: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    reward: str                        # exact integer ALEX string
    currency: str = "ALEX"
    status: str = "OPEN"
    remote: bool = True
    city_id: Optional[str] = None
    city_name: Optional[str] = None
    duration_days: int = 7
    application_count: int = 0
    accepted_application_id: Optional[str] = None
    work_order_id: Optional[str] = None
    escrow_locked: bool = False
    closed_at: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class WorkApplication(BaseDocument):
    listing_id: str
    worker_user_id: str
    worker_alexander_id: Optional[str] = None
    employer_user_id: str
    employer_business_id: Optional[str] = None
    message: Optional[str] = None
    status: str = "APPLIED"
    responded_at: Optional[str] = None


class WorkOrder(BaseDocument):
    """One accepted engagement: escrow, delivery, approval and payment."""

    listing_id: str
    application_id: str
    employer_user_id: str
    worker_user_id: str
    # Phase 7 (additive) — business-backed engagements.
    employer_type: str = "CITIZEN"
    employer_business_id: Optional[str] = None
    employer_display: Optional[str] = None
    payer_account_id: Optional[str] = None
    work_type: str
    title: str
    reward: str
    currency: str = "ALEX"
    status: str = "IN_PROGRESS"
    submission: Optional[str] = None
    submitted_at: Optional[str] = None
    approved_at: Optional[str] = None
    cancelled_at: Optional[str] = None
    rejection_reason: Optional[str] = None
    payment_transaction_id: Optional[str] = None
    earning_transaction_id: Optional[str] = None
    escrow_locked: bool = False
    city_id: Optional[str] = None
    xp_awarded: int = 0


class WorkReview(BaseDocument):
    work_order_id: str
    reviewer_user_id: str
    reviewee_user_id: str
    rating: int = 5
    comment: Optional[str] = None


class LearningCompletion(BaseDocument):
    user_id: str
    activity_code: str
    skill_code: str
    xp: int = 0


class ChallengeCompletion(BaseDocument):
    user_id: str
    challenge_code: str
    period_key: str
    xp: int = 0
    alex: str = "0"
    reward_transaction_id: Optional[str] = None


class CitizenAchievement(BaseDocument):
    user_id: str
    achievement_code: str
    awarded_at: str = Field(default_factory=utcnow_iso)
    metadata: dict = Field(default_factory=dict)


class DigitalProduct(BaseDocument):
    creator_user_id: str
    creator_alexander_id: Optional[str] = None
    # Phase 7 (additive): a product may be published by a business. Sale
    # proceeds then settle to the business treasury through the same economy.
    owner_type: str = "CITIZEN"
    business_id: Optional[str] = None
    business_name: Optional[str] = None
    seller_display: Optional[str] = None
    payee_account_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    product_type: str = "OTHER"
    price: str = "0"
    currency: str = "ALEX"
    status: str = "DRAFT"
    visibility: str = "PUBLIC"
    version: str = "1.0"
    sales_count: int = 0
    revenue: str = "0"
    skills: list[str] = Field(default_factory=list)
    media: dict = Field(default_factory=dict)
    # Reference information only. Alexander never executes citizen-supplied code.
    metadata: dict = Field(default_factory=dict)
    published_at: Optional[str] = None


class DigitalProductOrder(BaseDocument):
    product_id: str
    buyer_user_id: str
    creator_user_id: str
    business_id: Optional[str] = None
    payee_account_id: Optional[str] = None
    price: str
    currency: str = "ALEX"
    status: str = "COMPLETED"
    purchase_transaction_id: Optional[str] = None
    sale_transaction_id: Optional[str] = None


# ---------- Phase 6 request payloads ----------

class CareerUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=CAREER_TITLE_MAX_LENGTH)
    show_career: Optional[bool] = None
    show_skills: Optional[bool] = None
    show_work_history: Optional[bool] = None
    show_products: Optional[bool] = None
    show_earnings: Optional[bool] = None
    show_on_leaderboard: Optional[bool] = None


class CreateWorkRequest(BaseModel):
    work_type: str = Field(default="TASK", max_length=16)
    title: str = Field(min_length=4, max_length=WORK_TITLE_MAX_LENGTH)
    description: Optional[str] = Field(default=None, max_length=WORK_DESCRIPTION_MAX_LENGTH)
    skills: list[str] = Field(default_factory=list)
    reward: str = Field(min_length=1, max_length=40)
    remote: bool = True
    city_id: Optional[str] = Field(default=None, max_length=64)
    duration_days: int = Field(default=7, ge=1, le=WORK_MAX_DURATION_DAYS)
    # Phase 7 (additive, optional): post this opportunity as a business.
    business_id: Optional[str] = Field(default=None, max_length=64)
    salary_period: Optional[str] = Field(default=None, max_length=16)

    @field_validator("reward", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v)


class ApplyWorkRequest(BaseModel):
    message: Optional[str] = Field(default=None, max_length=500)


class SubmitWorkRequest(BaseModel):
    submission: str = Field(min_length=1, max_length=WORK_SUBMISSION_MAX_LENGTH)


class RejectWorkRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


class WorkReviewRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=WORK_REVIEW_COMMENT_MAX_LENGTH)


class CreateProductRequest(BaseModel):
    title: str = Field(min_length=3, max_length=PRODUCT_TITLE_MAX_LENGTH)
    description: Optional[str] = Field(default=None, max_length=PRODUCT_DESCRIPTION_MAX_LENGTH)
    product_type: str = Field(default="OTHER", max_length=24)
    price: str = Field(default="0", max_length=40)
    version: Optional[str] = Field(default="1.0", max_length=16)
    skills: list[str] = Field(default_factory=list)
    reference_url: Optional[str] = Field(default=None, max_length=500)
    # Phase 7 (additive, optional): publish this product as a business.
    business_id: Optional[str] = Field(default=None, max_length=64)

    @field_validator("price", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v)


class UpdateProductRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=PRODUCT_TITLE_MAX_LENGTH)
    description: Optional[str] = Field(default=None, max_length=PRODUCT_DESCRIPTION_MAX_LENGTH)
    price: Optional[str] = Field(default=None, max_length=40)
    version: Optional[str] = Field(default=None, max_length=16)
    status: Optional[str] = Field(default=None, max_length=16)

    @field_validator("price", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v) if v is not None else v


# ---------------------------------------------------------------------------
# Phase 7 — digital business, entrepreneurship and organizations
#
# Businesses reference the existing systems instead of duplicating them:
#   * ALEX lives in the Phase 2 economy (wallets/transactions/ledger)
#   * jobs are Phase 6 work listings
#   * products are Phase 6 digital products
#   * headquarters are Phase 4 world entities
#   * followers/messages/reports are Phase 5 social records
# Nothing below stores a balance, a ledger entry or an identity of its own.
# ---------------------------------------------------------------------------

class BusinessStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    SUSPENDED = "SUSPENDED"
    CLOSED = "CLOSED"


class BusinessVisibility(str, Enum):
    PUBLIC = "PUBLIC"
    LIMITED = "LIMITED"
    PRIVATE = "PRIVATE"


class BusinessMemberStatus(str, Enum):
    INVITED = "INVITED"
    ACTIVE = "ACTIVE"
    ON_LEAVE = "ON_LEAVE"
    RESIGNED = "RESIGNED"
    TERMINATED = "TERMINATED"


class BusinessEventType(str, Enum):
    CREATED = "BUSINESS_CREATED"
    LAUNCHED = "BUSINESS_LAUNCHED"
    STATUS_CHANGED = "BUSINESS_STATUS_CHANGED"
    PROFILE_UPDATED = "BUSINESS_PROFILE_UPDATED"
    HEADQUARTERS_CHANGED = "BUSINESS_HEADQUARTERS_CHANGED"
    MEMBER_INVITED = "BUSINESS_MEMBER_INVITED"
    MEMBER_JOINED = "BUSINESS_MEMBER_JOINED"
    MEMBER_ROLE_CHANGED = "BUSINESS_MEMBER_ROLE_CHANGED"
    MEMBER_LEFT = "BUSINESS_MEMBER_LEFT"
    OWNERSHIP_GRANTED = "BUSINESS_OWNERSHIP_GRANTED"
    OWNERSHIP_TRANSFER_REQUESTED = "BUSINESS_OWNERSHIP_TRANSFER_REQUESTED"
    OWNERSHIP_TRANSFERRED = "BUSINESS_OWNERSHIP_TRANSFERRED"
    CAPITAL_CONTRIBUTED = "BUSINESS_CAPITAL_CONTRIBUTED"
    DISTRIBUTION_PAID = "BUSINESS_DISTRIBUTION_PAID"
    EXPENSE_RECORDED = "BUSINESS_EXPENSE_RECORDED"
    PAYROLL_PROCESSED = "BUSINESS_PAYROLL_PROCESSED"
    WORK_CREATED = "BUSINESS_WORK_CREATED"
    WORK_COMPLETED = "BUSINESS_WORK_COMPLETED"
    PRODUCT_PUBLISHED = "BUSINESS_PRODUCT_PUBLISHED"
    PRODUCT_SOLD = "BUSINESS_PRODUCT_SOLD"
    LEVEL_UP = "BUSINESS_LEVEL_UP"
    ACHIEVEMENT_UNLOCKED = "BUSINESS_ACHIEVEMENT_UNLOCKED"
    CLOSED = "BUSINESS_CLOSED"


class BusinessFinancialType(str, Enum):
    """Accounting classification of an existing economy transaction."""

    BUSINESS_CAPITAL = "BUSINESS_CAPITAL"
    BUSINESS_REVENUE = "BUSINESS_REVENUE"
    BUSINESS_PRODUCT_REVENUE = "BUSINESS_PRODUCT_REVENUE"
    BUSINESS_EXPENSE = "BUSINESS_EXPENSE"
    BUSINESS_PAYROLL = "BUSINESS_PAYROLL"
    BUSINESS_WORK_PAYMENT = "BUSINESS_WORK_PAYMENT"
    BUSINESS_DISTRIBUTION = "BUSINESS_DISTRIBUTION"
    BUSINESS_REFUND = "BUSINESS_REFUND"


class Business(BaseDocument):
    """A fictional digital organization. Its ALEX lives in the Phase 2 economy.

    `treasury_account_id` is the account key used with `economy_service`; it is
    the business id itself, so the business owns exactly one wallet row in the
    existing `wallets` collection (account_type BUSINESS). No second wallet
    system, no second currency, no second ledger.
    """

    business_code: str
    name: str
    name_normalized: str
    short_name: Optional[str] = None
    tagline: Optional[str] = None
    description: Optional[str] = None
    story: Optional[str] = None
    category: str
    industry: Optional[str] = None
    founder_user_id: str
    founder_alexander_id: Optional[str] = None
    status: str = BusinessStatus.DRAFT.value
    visibility: str = BusinessVisibility.PUBLIC.value
    headquarters: dict = Field(default_factory=dict)
    logo: dict = Field(default_factory=dict)
    banner: dict = Field(default_factory=dict)
    brand_color: Optional[str] = None
    treasury_account_id: str

    # Accounting mirrors of settled economy transactions (never a balance).
    capital_contributed: str = "0"
    revenue_total: str = "0"
    expense_total: str = "0"
    payroll_total: str = "0"
    distribution_total: str = "0"

    # Server-derived statistics.
    member_count: int = 1
    employee_count: int = 0
    work_open_count: int = 0
    work_completed_count: int = 0
    work_cancelled_count: int = 0
    product_count: int = 0
    product_published_count: int = 0
    product_sales_count: int = 0
    follower_count: int = 0
    review_total: int = 0
    review_count: int = 0
    engaged_city_ids: list[str] = Field(default_factory=list)

    xp: int = 0
    level: int = 1
    level_label: str = "Startup"
    reputation_score: int = 50
    reputation_computed_at: Optional[str] = None
    estimated_value: str = "0"

    settings: dict = Field(default_factory=dict)
    launched_at: Optional[str] = None
    paused_at: Optional[str] = None
    suspended_at: Optional[str] = None
    closed_at: Optional[str] = None
    status_reason: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class BusinessMember(BaseDocument):
    """Employment/membership. Separate from ownership by design."""

    business_id: str
    user_id: str
    alexander_id: Optional[str] = None
    role: str = "EMPLOYEE"
    title: Optional[str] = None
    status: str = BusinessMemberStatus.INVITED.value
    permissions: list[str] = Field(default_factory=list)
    salary: str = "0"                  # fictional payroll amount per run
    salary_period: str = "MONTHLY"
    invited_by_user_id: Optional[str] = None
    invited_at: Optional[str] = None
    joined_at: Optional[str] = None
    left_at: Optional[str] = None
    work_completed: int = 0
    total_paid: str = "0"
    show_publicly: bool = True
    metadata: dict = Field(default_factory=dict)


class BusinessOwnership(BaseDocument):
    """Fictional ownership units. Not a security, not tradable, no dividends."""

    business_id: str
    holder_user_id: str
    holder_alexander_id: Optional[str] = None
    units: int = 0                     # of BUSINESS_OWNERSHIP_UNITS_TOTAL
    role: str = "FOUNDER"
    status: str = "ACTIVE"
    acquired_at: Optional[str] = None
    transferred_at: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class BusinessEvent(BaseDocument):
    """Append-only business history. Never deleted, even on closure."""

    business_id: str
    event_type: str
    actor_user_id: Optional[str] = None
    target_user_id: Optional[str] = None
    message: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class BusinessFinancialRecord(BaseDocument):
    """Business-side accounting reference to an existing economy transaction.

    The authoritative money record is always the Phase 2 transaction/ledger
    entry referenced here. This document adds business context only.
    """

    business_id: str
    record_type: str
    direction: str                     # IN | OUT
    amount: str
    currency: str = "ALEX"
    counterparty_user_id: Optional[str] = None
    counterparty_alexander_id: Optional[str] = None
    transaction_id: Optional[str] = None
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    description: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


class BusinessPayrollRun(BaseDocument):
    """Orchestration record only — every payment is an economy transaction."""

    business_id: str
    actor_user_id: str
    status: str = "PENDING"            # PENDING | COMPLETED | PARTIAL | FAILED
    period_key: Optional[str] = None
    member_count: int = 0
    paid_count: int = 0
    total_amount: str = "0"
    paid_amount: str = "0"
    results: list[dict] = Field(default_factory=list)
    completed_at: Optional[str] = None
    failure_reason: Optional[str] = None


class BusinessAchievement(BaseDocument):
    business_id: str
    achievement_code: str
    awarded_at: str = Field(default_factory=utcnow_iso)
    metadata: dict = Field(default_factory=dict)


class BusinessOwnershipTransfer(BaseDocument):
    """Consent-based ownership transfer. Nothing moves without acceptance."""

    business_id: str
    from_user_id: str
    to_user_id: str
    to_alexander_id: Optional[str] = None
    units: int = 0
    include_control: bool = True
    status: str = "PENDING"            # PENDING | ACCEPTED | DECLINED | CANCELLED
    message: Optional[str] = None
    responded_at: Optional[str] = None


# ---------- Phase 7 request payloads ----------

class CreateBusinessRequest(BaseModel):
    name: str = Field(min_length=BUSINESS_NAME_MIN_LENGTH, max_length=BUSINESS_NAME_MAX_LENGTH)
    short_name: Optional[str] = Field(default=None, max_length=BUSINESS_SHORT_NAME_MAX_LENGTH)
    category: str = Field(min_length=2, max_length=40)
    industry: Optional[str] = Field(default=None, max_length=40)
    tagline: Optional[str] = Field(default=None, max_length=BUSINESS_TAGLINE_MAX_LENGTH)
    description: Optional[str] = Field(default=None, max_length=BUSINESS_DESCRIPTION_MAX_LENGTH)
    story: Optional[str] = Field(default=None, max_length=BUSINESS_STORY_MAX_LENGTH)
    city_id: Optional[str] = Field(default=None, max_length=64)
    district_id: Optional[str] = Field(default=None, max_length=64)
    building_id: Optional[str] = Field(default=None, max_length=64)
    brand_color: Optional[str] = Field(default=None, max_length=16)
    logo_media_id: Optional[str] = Field(default=None, max_length=64)
    visibility: Optional[str] = Field(default=None, max_length=16)
    initial_capital: Optional[str] = Field(default=None, max_length=40)
    client_reference: Optional[str] = Field(default=None, max_length=128)

    @field_validator("initial_capital", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v) if v is not None else v


class UpdateBusinessRequest(BaseModel):
    short_name: Optional[str] = Field(default=None, max_length=BUSINESS_SHORT_NAME_MAX_LENGTH)
    tagline: Optional[str] = Field(default=None, max_length=BUSINESS_TAGLINE_MAX_LENGTH)
    description: Optional[str] = Field(default=None, max_length=BUSINESS_DESCRIPTION_MAX_LENGTH)
    story: Optional[str] = Field(default=None, max_length=BUSINESS_STORY_MAX_LENGTH)
    industry: Optional[str] = Field(default=None, max_length=40)
    brand_color: Optional[str] = Field(default=None, max_length=16)
    logo_media_id: Optional[str] = Field(default=None, max_length=64)
    banner_media_id: Optional[str] = Field(default=None, max_length=64)
    visibility: Optional[str] = Field(default=None, max_length=16)
    city_id: Optional[str] = Field(default=None, max_length=64)
    district_id: Optional[str] = Field(default=None, max_length=64)
    building_id: Optional[str] = Field(default=None, max_length=64)


class BusinessSettingsRequest(BaseModel):
    show_team: Optional[bool] = None
    show_finance_summary: Optional[bool] = None
    allow_contact: Optional[bool] = None
    allow_applications: Optional[bool] = None
    show_on_city_page: Optional[bool] = None
    visibility: Optional[str] = Field(default=None, max_length=16)


class BusinessStatusRequest(BaseModel):
    status: str = Field(max_length=16)
    reason: Optional[str] = Field(default=None, max_length=500)


class BusinessCapitalRequest(BaseModel):
    amount: str = Field(min_length=1, max_length=40)
    note: Optional[str] = Field(default=None, max_length=140)
    client_reference: Optional[str] = Field(default=None, max_length=128)

    @field_validator("amount", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v)


class BusinessDistributionRequest(BaseModel):
    alexander_id: Optional[str] = Field(default=None, max_length=64)
    amount: str = Field(min_length=1, max_length=40)
    note: Optional[str] = Field(default=None, max_length=140)
    client_reference: Optional[str] = Field(default=None, max_length=128)

    @field_validator("amount", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v)


class BusinessExpenseRequest(BaseModel):
    amount: str = Field(min_length=1, max_length=40)
    category: Optional[str] = Field(default=None, max_length=40)
    note: Optional[str] = Field(default=None, max_length=140)
    client_reference: Optional[str] = Field(default=None, max_length=128)

    @field_validator("amount", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v)


class BusinessInviteRequest(BaseModel):
    alexander_id: str = Field(min_length=3, max_length=64)
    role: str = Field(default="EMPLOYEE", max_length=24)
    title: Optional[str] = Field(default=None, max_length=CAREER_TITLE_MAX_LENGTH)
    salary: Optional[str] = Field(default=None, max_length=40)
    message: Optional[str] = Field(default=None, max_length=500)

    @field_validator("salary", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v) if v is not None else v


class BusinessInviteResponseRequest(BaseModel):
    accept: bool = True


class BusinessMemberUpdateRequest(BaseModel):
    role: Optional[str] = Field(default=None, max_length=24)
    title: Optional[str] = Field(default=None, max_length=CAREER_TITLE_MAX_LENGTH)
    salary: Optional[str] = Field(default=None, max_length=40)
    status: Optional[str] = Field(default=None, max_length=16)

    @field_validator("salary", mode="before")
    @classmethod
    def as_digits(cls, v):
        return digits_only(v) if v is not None else v


class BusinessOwnershipGrantRequest(BaseModel):
    alexander_id: str = Field(min_length=3, max_length=64)
    units: int = Field(ge=1, le=10000)
    role: Optional[str] = Field(default="CO_FOUNDER", max_length=24)


class BusinessOwnershipTransferRequest(BaseModel):
    alexander_id: str = Field(min_length=3, max_length=64)
    units: Optional[int] = Field(default=None, ge=1, le=10000)
    include_control: bool = True
    message: Optional[str] = Field(default=None, max_length=500)


class BusinessTransferResponseRequest(BaseModel):
    accept: bool = True


class BusinessPayrollRequest(BaseModel):
    member_ids: list[str] = Field(default_factory=list)
    note: Optional[str] = Field(default=None, max_length=140)
    client_reference: Optional[str] = Field(default=None, max_length=128)


class BusinessMemberPrivacyRequest(BaseModel):
    show_publicly: bool = True


# ---------------------------------------------------------------------------
# Social discovery pivot — Meet. Connect. Date. Live.
#
# Additive only. People profiles extend `CitizenProfile`; dating interest and
# matches live on the one authoritative `relationships` graph (kind INTEREST /
# PASS). Only genuinely new concepts get their own collections below.
# ---------------------------------------------------------------------------

class DatingProfile(BaseDocument):
    """Opt-in dating layer. Hidden unless the owner explicitly enables it."""

    user_id: str
    enabled: bool = False
    visibility: str = "DATING_MEMBERS"      # DATING_MEMBERS | CONNECTIONS | HIDDEN
    intent: Optional[str] = None            # config.DATING_INTENT_OPTIONS
    gender: Optional[str] = None            # never shown unless show_gender
    show_gender: bool = False
    interested_in: list[str] = Field(default_factory=list)
    age_min: int = 18
    age_max: int = 99
    ideal_connection: Optional[str] = None
    relationship_preferences: list[str] = Field(default_factory=list)
    activities: list[str] = Field(default_factory=list)
    conversation_starters: list[str] = Field(default_factory=list)
    boundaries: Optional[str] = None


class ProfileInteraction(BaseDocument):
    """Lightweight interaction history (profile views). One row per viewer/target/day."""

    kind: str = "VIEW"
    actor_user_id: str
    target_user_id: str
    day: str


class ExperienceStatus(str, Enum):
    OPEN = "OPEN"
    FULL = "FULL"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    REMOVED = "REMOVED"          # moderation only


class Experience(BaseDocument):
    host_user_id: str
    title: str
    category: str
    description: Optional[str] = None
    visibility: str = "PUBLIC"
    looking_for_company: bool = True
    # Happens inside the Alexander world: references existing geography only.
    city_id: Optional[str] = None
    city_name: Optional[str] = None
    country_name: Optional[str] = None
    place_id: Optional[str] = None
    place_name: Optional[str] = None
    starts_at: Optional[str] = None
    duration_minutes: int = 60
    capacity: int = 2
    participant_count: int = 1
    status: str = ExperienceStatus.OPEN.value
    interests: list[str] = Field(default_factory=list)
    moderation_note: Optional[str] = None


class ExperienceParticipant(BaseDocument):
    experience_id: str
    user_id: str
    role: str = "GUEST"          # HOST | GUEST
    status: str = "JOINED"       # JOINED | LEFT


class ExperienceInvitation(BaseDocument):
    experience_id: str
    inviter_user_id: str
    invitee_user_id: str
    message: Optional[str] = None
    status: str = "PENDING"      # PENDING | ACCEPTED | DECLINED | CANCELLED
    responded_at: Optional[str] = None


class Verification(BaseDocument):
    """Future trust architecture. No provider is integrated — records are system-set only."""

    user_id: str
    kind: str                    # config.VERIFICATION_KINDS
    status: str = "UNVERIFIED"   # UNVERIFIED | PENDING | VERIFIED | REJECTED
    provider: Optional[str] = None
    verified_at: Optional[str] = None


# ---------- Social discovery request payloads ----------

class PeopleProfileUpdateRequest(BaseModel):
    headline: Optional[str] = Field(default=None, max_length=DIGITAL_TITLE_MAX_LENGTH)
    intro: Optional[str] = Field(default=None, max_length=400)
    birth_date: Optional[str] = Field(default=None, max_length=10)
    home_city: Optional[str] = Field(default=None, max_length=60)
    home_country: Optional[str] = Field(default=None, max_length=60)
    languages: Optional[list[str]] = None
    interests: Optional[list[str]] = None
    looking_for: Optional[list[str]] = None
    personality: Optional[str] = Field(default=None, max_length=280)
    lifestyle_tags: Optional[list[str]] = None
    occupation: Optional[str] = Field(default=None, max_length=80)
    education: Optional[str] = Field(default=None, max_length=80)
    travel_interests: Optional[list[str]] = None
    quick_answers: Optional[list[dict]] = None
    prompts: Optional[list[dict]] = None
    home_region: Optional[str] = Field(default=None, max_length=60)
    nationality: Optional[str] = Field(default=None, max_length=60)
    places_lived: Optional[list[str]] = None
    places_visited: Optional[list[str]] = None
    want_to_visit: Optional[list[str]] = None


class DailyAnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=80)
    show_on_profile: bool = True


class DailyAnswer(BaseDocument):
    """One optional answer per person per day to the light daily question."""

    user_id: str
    day: str
    question_key: str
    answer: str
    show_on_profile: bool = True


class DatingProfileUpdateRequest(BaseModel):
    enabled: Optional[bool] = None
    visibility: Optional[str] = None
    intent: Optional[str] = None
    gender: Optional[str] = None
    show_gender: Optional[bool] = None
    interested_in: Optional[list[str]] = None
    age_min: Optional[int] = Field(default=None, ge=18, le=100)
    age_max: Optional[int] = Field(default=None, ge=18, le=100)
    ideal_connection: Optional[str] = Field(default=None, max_length=280)
    relationship_preferences: Optional[list[str]] = None
    activities: Optional[list[str]] = None
    conversation_starters: Optional[list[str]] = None
    boundaries: Optional[str] = Field(default=None, max_length=280)


class InterestRequest(BaseModel):
    alexander_id: str = Field(min_length=3, max_length=64)


class CreateExperienceRequest(BaseModel):
    title: str = Field(min_length=3, max_length=90)
    category: str = Field(min_length=3, max_length=32)
    description: Optional[str] = Field(default=None, max_length=800)
    visibility: str = "PUBLIC"
    looking_for_company: bool = True
    city_id: Optional[str] = Field(default=None, max_length=64)
    place_id: Optional[str] = Field(default=None, max_length=64)
    starts_at: Optional[str] = Field(default=None, max_length=40)
    duration_minutes: int = Field(default=60, ge=15, le=24 * 60)
    capacity: int = Field(default=2, ge=2, le=50)
    interests: Optional[list[str]] = None
    invite_alexander_id: Optional[str] = Field(default=None, max_length=64)
    invite_message: Optional[str] = Field(default=None, max_length=280)


class ExperienceInviteRequest(BaseModel):
    alexander_id: str = Field(min_length=3, max_length=64)
    message: Optional[str] = Field(default=None, max_length=280)


class MessageReactionRequest(BaseModel):
    emoji: Optional[str] = Field(default=None, max_length=8)


class ConversationMuteRequest(BaseModel):
    muted: bool = True


class ExperienceModerationRequest(BaseModel):
    action: str = Field(pattern="^(REMOVE|RESTORE)$")
    note: Optional[str] = Field(default=None, max_length=300)


# ---------- Refinement pass: gallery, group chat, safety dashboard ----------

class PhotoAddRequest(BaseModel):
    media_path: str = Field(min_length=3, max_length=300)


class PhotoOrderRequest(BaseModel):
    photo_ids: list[str] = Field(default_factory=list, max_length=12)


class GroupMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    client_reference: Optional[str] = Field(default=None, max_length=64)


class ReportNoteRequest(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


class ModerationActionRequest(BaseModel):
    action: str = Field(pattern="^(WARN|SUSPEND_USER|RESTORE_USER|HIDE_DATING_PROFILE|REMOVE_EXPERIENCE|NO_ACTION)$")
    note: Optional[str] = Field(default=None, max_length=500)
    resolve: bool = False


# ---------------------------------------------------------------------------
# Personal invites (growth measurement only — no rewards, no ALEX economy impact)
# ---------------------------------------------------------------------------
class Invite(BaseDocument):
    """One personal invite code per member. The code is random — never derived from ids/email."""

    user_id: str
    code: str


class InviteEvent(BaseDocument):
    """GENERATED | OPENED | SIGNUP_STARTED | SIGNUP_COMPLETED | ONBOARDED."""

    code: str
    inviter_user_id: str
    event: str
    visitor: Optional[str] = None       # random client token (dedupe), not personal data
    invitee_user_id: Optional[str] = None


class InviteVisitorRequest(BaseModel):
    visitor: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class InviteClaimRequest(BaseModel):
    code: str = Field(min_length=6, max_length=16)
