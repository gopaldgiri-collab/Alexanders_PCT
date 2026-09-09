"""Domain models. Internal identity is an immutable UUID stored as Mongo `_id`."""
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .config import (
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


class RelationshipKind(str, Enum):
    FOLLOW = "FOLLOW"
    CONNECTION = "CONNECTION"
    BLOCK = "BLOCK"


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


class ReportReason(str, Enum):
    SPAM = "SPAM"
    HARASSMENT = "HARASSMENT"
    IMPERSONATION = "IMPERSONATION"
    SCAM = "SCAM"
    INAPPROPRIATE_CONTENT = "INAPPROPRIATE_CONTENT"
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
    message: Optional[str] = None
    status: str = "APPLIED"
    responded_at: Optional[str] = None


class WorkOrder(BaseDocument):
    """One accepted engagement: escrow, delivery, approval and payment."""

    listing_id: str
    application_id: str
    employer_user_id: str
    worker_user_id: str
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
