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
