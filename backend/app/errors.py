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
