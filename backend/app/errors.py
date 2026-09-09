"""Consistent, non-leaking API errors."""
from fastapi import HTTPException


class ApiError(HTTPException):
    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(status_code=status_code, detail={"code": code, "message": message})


def unauthorized(message="Your session has expired. Please log in again."):
    return ApiError(401, "UNAUTHORIZED", message)


def forbidden(message="You do not have permission to perform this action."):
    return ApiError(403, "FORBIDDEN", message)


def invalid_request(message="Invalid request."):
    return ApiError(400, "INVALID_REQUEST", message)


def not_found(code="ACCOUNT_NOT_FOUND", message="Account not found."):
    return ApiError(404, code, message)


def account_suspended():
    return ApiError(403, "ACCOUNT_SUSPENDED", "Your account is currently unavailable.")


def onboarding_incomplete():
    return ApiError(409, "ONBOARDING_INCOMPLETE", "Complete onboarding to enter Alexander.")


def identity_unavailable():
    return ApiError(409, "ALEXANDER_ID_UNAVAILABLE", "Could not assign an Alexander ID. Please try again.")


def conflict(code: str, message: str):
    return ApiError(409, code, message)


def rate_limited(message="Too many attempts. Please try again later."):
    return ApiError(429, "RATE_LIMITED", message)


# ---------------------------------------------------------------------------
# Phase 2 — economy errors
# ---------------------------------------------------------------------------

def insufficient_balance():
    return ApiError(409, "INSUFFICIENT_BALANCE", "You do not have enough available ALEX for this transaction.")


def invalid_amount(message="Enter a whole ALEX amount greater than zero."):
    return ApiError(400, "INVALID_AMOUNT", message)


def invalid_recipient(message="That Alexander ID does not exist."):
    return ApiError(404, "INVALID_RECIPIENT", message)


def self_transfer():
    return ApiError(400, "SELF_TRANSFER_NOT_ALLOWED", "You cannot transfer ALEX to yourself.")


def wallet_not_active(message="This wallet cannot perform transactions right now."):
    return ApiError(409, "WALLET_NOT_ACTIVE", message)


def wallet_frozen(message="This wallet is frozen and cannot perform transactions."):
    return ApiError(409, "WALLET_FROZEN", message)


def transaction_limit_exceeded(message="This transaction exceeds your transfer limits."):
    return ApiError(409, "TRANSACTION_LIMIT_EXCEEDED", message)


def duplicate_transaction():
    return ApiError(409, "DUPLICATE_TRANSACTION", "This transaction is already being processed.")


def invalid_currency():
    return ApiError(400, "INVALID_CURRENCY", "Unsupported currency.")


def transaction_failed(message="The transaction could not be completed. No ALEX was moved."):
    return ApiError(409, "TRANSACTION_FAILED", message)


# ---------------------------------------------------------------------------
# Phase 3 — asset, ownership and marketplace errors
# ---------------------------------------------------------------------------

def asset_not_found():
    return ApiError(404, "ASSET_NOT_FOUND", "This asset does not exist.")


def asset_not_available():
    return ApiError(409, "ASSET_NO_LONGER_AVAILABLE", "This asset is no longer available.")


def asset_not_sellable(message="This asset cannot be listed for sale right now."):
    return ApiError(409, "ASSET_NOT_SELLABLE", message)


def not_asset_owner():
    return ApiError(403, "NOT_ASSET_OWNER", "You do not own this asset.")


def listing_not_found():
    return ApiError(404, "LISTING_NOT_FOUND", "This listing does not exist.")


def listing_not_active():
    return ApiError(409, "LISTING_NOT_ACTIVE", "This listing is no longer active.")


def listing_already_exists():
    return ApiError(409, "LISTING_ALREADY_EXISTS", "This asset is already listed for sale.")


def listing_price_below_minimum(minimum: str):
    return ApiError(
        400, "LISTING_PRICE_BELOW_MINIMUM",
        f"This asset cannot be resold below its required 10% minimum increase of {int(minimum):,} ALEX.",
    )


def cannot_buy_own_asset():
    return ApiError(400, "CANNOT_BUY_OWN_ASSET", "You cannot purchase your own listing.")


def order_not_found():
    return ApiError(404, "ORDER_NOT_FOUND", "This order does not exist.")


def invalid_asset_definition(message="Invalid asset definition."):
    return ApiError(400, "INVALID_ASSET_DEFINITION", message)


# ---------------------------------------------------------------------------
# Phase 4 — world, location, home and travel errors
# ---------------------------------------------------------------------------

def location_not_found(message="This location does not exist in Alexander."):
    return ApiError(404, "LOCATION_NOT_FOUND", message)


def city_not_active():
    return ApiError(409, "CITY_NOT_ACTIVE", "This city is not open to citizens yet.")


def invalid_destination(message="That destination is not available."):
    return ApiError(400, "INVALID_DESTINATION", message)


def home_not_owned():
    return ApiError(403, "HOME_NOT_OWNED", "You can only make a property you own your home.")


def invalid_home_property(message="Only an active residential property can be your home."):
    return ApiError(400, "INVALID_HOME_PROPERTY", message)


def travel_not_allowed(message="This journey is not allowed right now."):
    return ApiError(409, "TRAVEL_NOT_ALLOWED", message)


def travel_not_found():
    return ApiError(404, "TRAVEL_NOT_FOUND", "This journey does not exist.")


def private_location():
    return ApiError(403, "PRIVATE_LOCATION", "This citizen's location is private.")


# ---------------------------------------------------------------------------
# Phase 5 — digital society errors
#
# Blocked citizens deliberately receive generic restrictions: the API never
# reveals that a block exists or who created it.
# ---------------------------------------------------------------------------

def citizen_not_found():
    return ApiError(404, "CITIZEN_NOT_FOUND", "This citizen is not available.")


def profile_private():
    return ApiError(403, "PROFILE_PRIVATE", "This citizen keeps their profile private.")


def self_interaction(message="You cannot do that with your own citizen identity."):
    return ApiError(400, "SELF_INTERACTION_NOT_ALLOWED", message)


def interaction_not_allowed(message="This interaction is not available."):
    return ApiError(403, "INTERACTION_NOT_ALLOWED", message)


def already_following():
    return ApiError(409, "ALREADY_FOLLOWING", "You already follow this citizen.")


def not_following():
    return ApiError(409, "NOT_FOLLOWING", "You do not follow this citizen.")


def connection_exists(message="A connection with this citizen already exists."):
    return ApiError(409, "CONNECTION_EXISTS", message)


def connection_not_found():
    return ApiError(404, "CONNECTION_NOT_FOUND", "This connection request does not exist.")


def connection_not_pending():
    return ApiError(409, "CONNECTION_NOT_PENDING", "This connection request is no longer pending.")


def connections_not_accepted():
    return ApiError(403, "CONNECTIONS_NOT_ACCEPTED", "This citizen is not accepting connection requests.")


def messages_not_accepted():
    return ApiError(403, "MESSAGES_NOT_ACCEPTED", "This citizen is not accepting messages right now.")


def conversation_not_found():
    return ApiError(404, "CONVERSATION_NOT_FOUND", "This conversation does not exist.")


def message_not_found():
    return ApiError(404, "MESSAGE_NOT_FOUND", "This message does not exist.")


def message_too_long(maximum: int):
    return ApiError(400, "MESSAGE_TOO_LONG", f"Messages can be up to {maximum} characters.")


def notification_not_found():
    return ApiError(404, "NOTIFICATION_NOT_FOUND", "This notification does not exist.")


def report_not_found():
    return ApiError(404, "REPORT_NOT_FOUND", "This report does not exist.")


def invalid_report_target(message="This cannot be reported."):
    return ApiError(400, "INVALID_REPORT_TARGET", message)


def feature_disabled(message="This part of Alexander is not available right now."):
    return ApiError(403, "FEATURE_DISABLED", message)


def featured_limit_reached(maximum: int):
    return ApiError(400, "FEATURED_LIMIT_REACHED", f"You can feature up to {maximum} holdings.")


# ---------------------------------------------------------------------------
# Phase 6 — digital work, skills and creation errors
# ---------------------------------------------------------------------------

def work_not_found():
    return ApiError(404, "WORK_NOT_FOUND", "This work listing is not available.")


def work_not_open():
    return ApiError(409, "WORK_NOT_OPEN", "This work is no longer open.")


def work_invalid_state(message="This work cannot change state right now."):
    return ApiError(409, "WORK_INVALID_STATE", message)


def work_limit_reached(maximum: int):
    return ApiError(409, "WORK_LIMIT_REACHED",
                    f"You can keep up to {maximum} work listings open at once.")


def application_not_found():
    return ApiError(404, "APPLICATION_NOT_FOUND", "This application does not exist.")


def already_applied():
    return ApiError(409, "ALREADY_APPLIED", "You have already applied for this work.")


def work_order_not_found():
    return ApiError(404, "WORK_ORDER_NOT_FOUND", "This engagement does not exist.")


def review_exists():
    return ApiError(409, "REVIEW_EXISTS", "You have already reviewed this work.")


def product_not_found():
    return ApiError(404, "PRODUCT_NOT_FOUND", "This digital product is not available.")


def product_invalid_state(message="This product cannot change state right now."):
    return ApiError(409, "PRODUCT_INVALID_STATE", message)


def product_already_owned():
    return ApiError(409, "PRODUCT_ALREADY_OWNED", "You already own this digital product.")


def skill_not_found():
    return ApiError(404, "SKILL_NOT_FOUND", "This skill does not exist in Alexander.")


def learning_already_completed():
    return ApiError(409, "LEARNING_COMPLETED", "You have already completed this activity.")


def challenge_not_found():
    return ApiError(404, "CHALLENGE_NOT_FOUND", "This challenge does not exist.")


def challenge_not_ready(message="You have not met the requirement for this challenge yet."):
    return ApiError(409, "CHALLENGE_NOT_READY", message)


def challenge_already_claimed():
    return ApiError(409, "CHALLENGE_ALREADY_CLAIMED", "You have already claimed this challenge.")


# ---------------------------------------------------------------------------
# Phase 7 — digital business, entrepreneurship and organizations errors
# ---------------------------------------------------------------------------

def business_not_found():
    return ApiError(404, "BUSINESS_NOT_FOUND", "This business is not available.")


def business_name_taken():
    return ApiError(409, "BUSINESS_NAME_TAKEN", "That business name already exists in Alexander.")


def business_name_not_allowed(message="That business name is not available in Alexander."):
    return ApiError(400, "BUSINESS_NAME_NOT_ALLOWED", message)


def business_invalid_state(message="This business cannot do that right now."):
    return ApiError(409, "BUSINESS_INVALID_STATE", message)


def business_limit_reached(maximum: int):
    return ApiError(409, "BUSINESS_LIMIT_REACHED",
                    f"You can run up to {maximum} businesses at once.")


def business_forbidden(message="You do not have permission to do this for this business."):
    return ApiError(403, "BUSINESS_FORBIDDEN", message)


def business_member_not_found():
    return ApiError(404, "BUSINESS_MEMBER_NOT_FOUND", "This team member does not exist.")


def business_member_exists():
    return ApiError(409, "BUSINESS_MEMBER_EXISTS", "This citizen is already part of the team.")


def business_member_limit_reached(maximum: int):
    return ApiError(409, "BUSINESS_MEMBER_LIMIT_REACHED",
                    f"A business can have up to {maximum} team members.")


def business_invalid_role(message="Choose a valid business role."):
    return ApiError(400, "BUSINESS_INVALID_ROLE", message)


def business_invalid_ownership(message="Business ownership must remain valid."):
    return ApiError(400, "BUSINESS_INVALID_OWNERSHIP", message)


def business_transfer_not_found():
    return ApiError(404, "BUSINESS_TRANSFER_NOT_FOUND", "This ownership transfer does not exist.")


def business_transfer_pending():
    return ApiError(409, "BUSINESS_TRANSFER_PENDING",
                    "An ownership transfer is already awaiting a response.")


def business_treasury_insufficient():
    return ApiError(409, "BUSINESS_TREASURY_INSUFFICIENT",
                    "The business does not have enough available ALEX for this.")


def business_has_open_escrow():
    return ApiError(409, "BUSINESS_HAS_OPEN_ESCROW",
                    "Settle active engagements before changing this.")


def business_payroll_empty():
    return ApiError(400, "BUSINESS_PAYROLL_EMPTY", "There is nobody to pay in this payroll run.")
