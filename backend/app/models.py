"""Domain models. Internal identity is an immutable UUID stored as Mongo `_id`."""
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .config import MIN_PASSWORD_LENGTH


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


class AccountStatusUpdateRequest(BaseModel):
    status: AccountStatus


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
