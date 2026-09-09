"""Phase 7 API — Alexander digital businesses, teams, ownership and finance.

Every mutation derives the acting citizen from the authenticated session and
every authorization decision is made server-side by `business_service`. Business
ids, roles, permissions, prices, salaries, ownership units, reputation, levels,
XP and statistics are never trusted from a client payload.

Static routes are declared before `{business_id}` routes so no dynamic path can
shadow them.
"""
from fastapi import APIRouter, Depends, Query, Request

from .. import config
from ..deps import client_ip, get_onboarded_user
from ..errors import feature_disabled
from ..models import (
    BusinessCapitalRequest, BusinessDistributionRequest, BusinessExpenseRequest,
    BusinessInviteRequest, BusinessInviteResponseRequest, BusinessMemberPrivacyRequest,
    BusinessMemberUpdateRequest, BusinessOwnershipGrantRequest,
    BusinessOwnershipTransferRequest, BusinessPayrollRequest, BusinessSettingsRequest,
    BusinessStatusRequest, BusinessTransferResponseRequest, CreateBusinessRequest,
    CreateProductRequest, CreateReportRequest, CreateWorkRequest, ReportReason,
    ReportTargetType, UpdateBusinessRequest, User,
)
from ..services import (
    business_hr_service, business_service, business_treasury_service, product_service,
    report_service, work_service,
)

router = APIRouter(prefix="/businesses", tags=["business"])


def require_flag(flag: str):
    if not config.FEATURE_FLAGS.get(flag):
        raise feature_disabled()


async def business_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("BUSINESS_ENABLED")
    return user


# ---------------------------------------------------------------------------
# Static routes — configuration, discovery and citizen-scoped views
# ---------------------------------------------------------------------------

@router.get("/config")
async def business_config(user: User = Depends(business_user)):
    return {
        "categories": [
            {"category": code, "label": definition["label"],
             "industries": definition["industries"]}
            for code, definition in config.BUSINESS_CATEGORIES.items()
        ],
        "roles": [
            {"role": role, "label": definition["label"], "rank": definition["rank"],
             "owner": bool(definition.get("owner")), "permissions": definition["permissions"]}
            for role, definition in config.BUSINESS_ROLES.items()
        ],
        "statuses": config.BUSINESS_STATUSES,
        "visibility_options": config.BUSINESS_VISIBILITY_OPTIONS,
        "levels": config.BUSINESS_LEVELS,
        "achievements": config.BUSINESS_ACHIEVEMENT_DEFINITIONS,
        "limits": {
            "max_per_citizen": config.BUSINESS_MAX_PER_CITIZEN,
            "min_capital": str(config.BUSINESS_MIN_CAPITAL_ALEX),
            "max_capital": str(config.BUSINESS_MAX_CAPITAL_ALEX),
            "max_salary": str(config.BUSINESS_MAX_SALARY_ALEX),
            "max_open_listings": config.BUSINESS_MAX_OPEN_LISTINGS,
            "max_members": config.BUSINESS_MAX_MEMBERS,
            "name_max_length": config.BUSINESS_NAME_MAX_LENGTH,
            "tagline_max_length": config.BUSINESS_TAGLINE_MAX_LENGTH,
            "description_max_length": config.BUSINESS_DESCRIPTION_MAX_LENGTH,
            "ownership_units_total": config.BUSINESS_OWNERSHIP_UNITS_TOTAL,
        },
        "feature_flags": {k: v for k, v in config.FEATURE_FLAGS.items()
                          if k.startswith("BUSINESS")},
        "disclaimer": config.BUSINESS_DISCLAIMER,
    }


@router.get("")
async def discover(q: str | None = Query(None, max_length=60),
                   category: str | None = Query(None, max_length=40),
                   industry: str | None = Query(None, max_length=40),
                   city: str | None = Query(None, max_length=64),
                   country: str | None = Query(None, max_length=64),
                   hiring: bool = Query(False),
                   with_products: bool = Query(False),
                   min_level: int | None = Query(None, ge=1, le=6),
                   sort: str = Query("TRENDING", max_length=16),
                   page: int = Query(1, ge=1),
                   page_size: int = Query(config.BUSINESS_PAGE_SIZE, ge=1,
                                          le=config.BUSINESS_PAGE_MAX_SIZE),
                   user: User = Depends(business_user)):
    require_flag("BUSINESS_DIRECTORY_ENABLED")
    return await business_service.discover(
        user.id, q=q, category=category, industry=industry, city=city, country=country,
        hiring=hiring, with_products=with_products, min_level=min_level, sort=sort,
        page=page, page_size=page_size,
    )


@router.post("")
async def create_business(payload: CreateBusinessRequest, request: Request,
                          user: User = Depends(business_user)):
    require_flag("BUSINESS_CREATION_ENABLED")
    return await business_service.create_business(user.id, payload, ip=client_ip(request))


@router.get("/sections")
async def sections(user: User = Depends(business_user)):
    require_flag("BUSINESS_DIRECTORY_ENABLED")
    return await business_service.sections(user.id)


@router.get("/mine")
async def mine(user: User = Depends(business_user)):
    return await business_service.my_businesses(user.id)


@router.get("/employment")
async def my_employment(user: User = Depends(business_user)):
    return await business_hr_service.my_employment(user.id)


@router.get("/transfers")
async def my_transfers(user: User = Depends(business_user)):
    return await business_hr_service.my_transfers(user.id)


@router.post("/transfers/{transfer_id}/respond")
async def respond_to_transfer(transfer_id: str, payload: BusinessTransferResponseRequest,
                              request: Request, user: User = Depends(business_user)):
    require_flag("BUSINESS_OWNERSHIP_TRANSFER_ENABLED")
    return await business_hr_service.respond_to_transfer(
        user.id, transfer_id, payload.accept, ip=client_ip(request))


@router.post("/members/{member_id}/respond")
async def respond_to_invite(member_id: str, payload: BusinessInviteResponseRequest,
                            request: Request, user: User = Depends(business_user)):
    return await business_hr_service.respond_to_invite(
        user.id, member_id, payload.accept, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Business profile
# ---------------------------------------------------------------------------

@router.get("/{business_id}")
async def business_profile(business_id: str, user: User = Depends(business_user)):
    return await business_service.profile(business_id, user.id)


@router.put("/{business_id}")
async def update_business(business_id: str, payload: UpdateBusinessRequest, request: Request,
                          user: User = Depends(business_user)):
    return await business_service.update_business(business_id, user.id, payload,
                                                  ip=client_ip(request))


@router.patch("/{business_id}/settings")
async def update_settings(business_id: str, payload: BusinessSettingsRequest, request: Request,
                          user: User = Depends(business_user)):
    return await business_service.update_settings(business_id, user.id, payload,
                                                  ip=client_ip(request))


@router.post("/{business_id}/activate")
async def activate(business_id: str, request: Request, user: User = Depends(business_user)):
    return await business_service.activate(business_id, user.id, ip=client_ip(request))


@router.patch("/{business_id}/status")
async def set_status(business_id: str, payload: BusinessStatusRequest, request: Request,
                     user: User = Depends(business_user)):
    return await business_service.set_status(
        business_id, user.id, payload.status, reason=payload.reason, ip=client_ip(request))


@router.get("/{business_id}/dashboard")
async def dashboard(business_id: str, user: User = Depends(business_user)):
    return await business_service.dashboard(business_id, user.id)


@router.get("/{business_id}/achievements")
async def achievements(business_id: str, user: User = Depends(business_user)):
    await business_service.require(business_id)
    return {"items": await business_service.achievements_for(business_id)}


@router.get("/{business_id}/events")
async def events(business_id: str,
                 limit: int = Query(config.BUSINESS_ACTIVITY_PAGE_SIZE, ge=1, le=50),
                 user: User = Depends(business_user)):
    await business_service.require(business_id)
    return {"items": await business_service.activity_for(business_id, limit_count=limit)}


# ---------------------------------------------------------------------------
# Team, roles and ownership
# ---------------------------------------------------------------------------

@router.get("/{business_id}/team")
async def team(business_id: str, user: User = Depends(business_user)):
    return await business_hr_service.team(business_id, user.id)


@router.post("/{business_id}/invites")
async def invite(business_id: str, payload: BusinessInviteRequest, request: Request,
                 user: User = Depends(business_user)):
    require_flag("BUSINESS_HIRING_ENABLED")
    return await business_hr_service.invite(business_id, user.id, payload,
                                            ip=client_ip(request))


@router.patch("/{business_id}/members/me/privacy")
async def member_privacy(business_id: str, payload: BusinessMemberPrivacyRequest,
                         user: User = Depends(business_user)):
    return await business_hr_service.set_member_privacy(business_id, user.id,
                                                        payload.show_publicly)


@router.patch("/{business_id}/members/{member_id}")
async def update_member(business_id: str, member_id: str, payload: BusinessMemberUpdateRequest,
                        request: Request, user: User = Depends(business_user)):
    return await business_hr_service.update_member(business_id, user.id, member_id, payload,
                                                   ip=client_ip(request))


@router.delete("/{business_id}/members/{member_id}")
async def end_employment(business_id: str, member_id: str, request: Request,
                         user: User = Depends(business_user)):
    return await business_hr_service.end_employment(business_id, user.id, member_id,
                                                    ip=client_ip(request))


@router.get("/{business_id}/ownership")
async def ownership(business_id: str, user: User = Depends(business_user)):
    return await business_hr_service.ownership_view(business_id, user.id)


@router.post("/{business_id}/ownership/grant")
async def grant_ownership(business_id: str, payload: BusinessOwnershipGrantRequest,
                          request: Request, user: User = Depends(business_user)):
    return await business_hr_service.grant_ownership(business_id, user.id, payload,
                                                     ip=client_ip(request))


@router.post("/{business_id}/ownership/transfer")
async def transfer_ownership(business_id: str, payload: BusinessOwnershipTransferRequest,
                             request: Request, user: User = Depends(business_user)):
    require_flag("BUSINESS_OWNERSHIP_TRANSFER_ENABLED")
    return await business_hr_service.request_transfer(business_id, user.id, payload,
                                                      ip=client_ip(request))


# ---------------------------------------------------------------------------
# Finance — always through the existing economy service
# ---------------------------------------------------------------------------

@router.get("/{business_id}/finance")
async def finance(business_id: str, user: User = Depends(business_user)):
    require_flag("BUSINESS_TREASURY_ENABLED")
    return await business_treasury_service.finance_view(business_id, user.id)


@router.post("/{business_id}/finance/capital")
async def contribute_capital(business_id: str, payload: BusinessCapitalRequest,
                             request: Request, user: User = Depends(business_user)):
    require_flag("BUSINESS_TREASURY_ENABLED")
    return await business_treasury_service.contribute_capital(
        business_id, user.id, payload.amount, note=payload.note,
        client_reference=payload.client_reference, ip=client_ip(request))


@router.post("/{business_id}/finance/distribute")
async def distribute(business_id: str, payload: BusinessDistributionRequest, request: Request,
                     user: User = Depends(business_user)):
    require_flag("BUSINESS_TREASURY_ENABLED")
    return await business_treasury_service.distribute(business_id, user.id, payload,
                                                      ip=client_ip(request))


@router.post("/{business_id}/finance/expense")
async def expense(business_id: str, payload: BusinessExpenseRequest, request: Request,
                  user: User = Depends(business_user)):
    require_flag("BUSINESS_TREASURY_ENABLED")
    return await business_treasury_service.expense(business_id, user.id, payload,
                                                   ip=client_ip(request))


@router.get("/{business_id}/payroll")
async def payroll_history(business_id: str, user: User = Depends(business_user)):
    require_flag("BUSINESS_PAYROLL_ENABLED")
    return await business_treasury_service.payroll_history(business_id, user.id)


@router.post("/{business_id}/payroll/preview")
async def payroll_preview(business_id: str, payload: BusinessPayrollRequest,
                          user: User = Depends(business_user)):
    require_flag("BUSINESS_PAYROLL_ENABLED")
    return await business_treasury_service.payroll_preview(business_id, user.id,
                                                           payload.member_ids or None)


@router.post("/{business_id}/payroll/run")
async def run_payroll(business_id: str, payload: BusinessPayrollRequest, request: Request,
                      user: User = Depends(business_user)):
    require_flag("BUSINESS_PAYROLL_ENABLED")
    return await business_treasury_service.run_payroll(business_id, user.id, payload,
                                                       ip=client_ip(request))


# ---------------------------------------------------------------------------
# Work Market and product integration (existing Phase 6 services)
# ---------------------------------------------------------------------------

@router.get("/{business_id}/jobs")
async def business_jobs(business_id: str, user: User = Depends(business_user)):
    await business_service.require(business_id)
    return {"items": await business_service.open_opportunities(business_id, user.id,
                                                               limit_count=48)}


@router.post("/{business_id}/jobs")
async def create_business_job(business_id: str, payload: CreateWorkRequest, request: Request,
                              user: User = Depends(business_user)):
    """Creates a Phase 6 work listing owned by this business (no second jobs system)."""
    require_flag("BUSINESS_HIRING_ENABLED")
    require_flag("WORK_MARKET_ENABLED")
    work_service.limit("WORK_CREATE", user.id)
    payload.business_id = business_id  # the path is authoritative, not the body
    return await work_service.create_listing(user.id, payload, ip=client_ip(request))


@router.get("/{business_id}/products")
async def business_products(business_id: str, user: User = Depends(business_user)):
    await business_service.require(business_id)
    return {"items": await business_service.business_products(business_id, user.id,
                                                              limit_count=48)}


@router.post("/{business_id}/products")
async def create_business_product(business_id: str, payload: CreateProductRequest,
                                  request: Request, user: User = Depends(business_user)):
    """Creates a Phase 6 digital product owned by this business.

    Products remain metadata/version records. Alexander never executes them.
    """
    require_flag("BUSINESS_PRODUCTS_ENABLED")
    require_flag("DIGITAL_PRODUCTS_ENABLED")
    product_service.limit("PRODUCT_CREATE", user.id)
    payload.business_id = business_id  # the path is authoritative, not the body
    return await product_service.create_product(user.id, payload, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Social — existing Phase 5 relationships, messaging and reporting
# ---------------------------------------------------------------------------

@router.post("/{business_id}/follow")
async def follow(business_id: str, request: Request, user: User = Depends(business_user)):
    require_flag("BUSINESS_SOCIAL_ENABLED")
    return await business_service.follow(user.id, business_id, ip=client_ip(request))


@router.delete("/{business_id}/follow")
async def unfollow(business_id: str, request: Request, user: User = Depends(business_user)):
    require_flag("BUSINESS_SOCIAL_ENABLED")
    return await business_service.unfollow(user.id, business_id, ip=client_ip(request))


@router.get("/{business_id}/contact")
async def contact(business_id: str, user: User = Depends(business_user)):
    """Resolves which citizen receives enquiries; messaging itself stays in Phase 5."""
    require_flag("BUSINESS_SOCIAL_ENABLED")
    require_flag("MESSAGING_ENABLED")
    return await business_service.contact_target(business_id, user.id)


@router.post("/{business_id}/report")
async def report(business_id: str, payload: CreateReportRequest, request: Request,
                 user: User = Depends(business_user)):
    await business_service.require(business_id)
    safe = CreateReportRequest(
        target_type=ReportTargetType.BUSINESS,
        target_id=business_id,
        reason=payload.reason or ReportReason.OTHER,
        description=payload.description,
    )
    return await report_service.create_report(user.id, safe, ip=client_ip(request))
