"""Phase 7 — business team, roles, permissions and fictional ownership.

Membership (employment) and ownership are deliberately separate records:

    business_members    -> who works here, in which role, with which permissions
    business_ownership  -> who holds fictional ownership units (basis points)

Ownership units are a game mechanic. They are not shares, not securities, not
tradable instruments and they pay no dividends. Total active units always equal
`config.BUSINESS_OWNERSHIP_UNITS_TOTAL`, validated server-side on every change.

Citizen privacy is never bypassed here: public team listings apply the Phase 5
visibility, discoverability and block rules on top of the business setting.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    business_forbidden, business_invalid_ownership, business_invalid_role,
    business_invalid_state, business_member_exists, business_member_limit_reached,
    business_member_not_found, business_transfer_not_found, business_transfer_pending,
    invalid_request,
)
from ..models import (
    BusinessEventType, BusinessMember, BusinessMemberStatus, BusinessOwnership,
    BusinessOwnershipTransfer, utcnow_iso,
)
from . import audit_service, business_service, career_service, citizen_service, social_service

logger = logging.getLogger("alexander.business.hr")


# ---------------------------------------------------------------------------
# Founder bootstrap
# ---------------------------------------------------------------------------

async def seed_founder(business_id: str, user_id: str,
                       alexander_id: str | None = None) -> BusinessMember:
    """Idempotently makes the creating citizen the founder and 100% owner."""
    now = utcnow_iso()
    member = BusinessMember(
        business_id=business_id, user_id=user_id, alexander_id=alexander_id,
        role=config.BUSINESS_FOUNDER_ROLE, title="Founder",
        status=BusinessMemberStatus.ACTIVE.value, joined_at=now,
    )
    try:
        await db.business_members.insert_one(member.to_mongo())
    except DuplicateKeyError:
        member = BusinessMember.from_mongo(await db.business_members.find_one(
            {"business_id": business_id, "user_id": user_id}))
    ownership = BusinessOwnership(
        business_id=business_id, holder_user_id=user_id, holder_alexander_id=alexander_id,
        units=config.BUSINESS_OWNERSHIP_UNITS_TOTAL, role=config.BUSINESS_FOUNDER_ROLE,
        status="ACTIVE", acquired_at=now,
    )
    try:
        await db.business_ownership.insert_one(ownership.to_mongo())
    except DuplicateKeyError:
        pass
    return member


# ---------------------------------------------------------------------------
# Role helpers
# ---------------------------------------------------------------------------

def _rank(role: str) -> int:
    return int(business_service.role_definition(role).get("rank", 0))


def validate_role(role: str) -> str:
    role = (role or "").upper()
    if role not in config.BUSINESS_ROLES:
        raise business_invalid_role()
    return role


def _require_rank_above(actor_role: str, target_role: str):
    """A member can never assign a role at or above their own rank."""
    if actor_role == config.BUSINESS_FOUNDER_ROLE:
        return
    if _rank(target_role) >= _rank(actor_role):
        raise business_forbidden("You cannot assign a role at or above your own.")


# ---------------------------------------------------------------------------
# Invitations and employment
# ---------------------------------------------------------------------------

async def invite(business_id: str, actor_user_id: str, payload, ip: str | None = None) -> dict:
    business_service.limit("BUSINESS_MEMBER", actor_user_id)
    business, actor = await business_service.require_permission(
        business_id, actor_user_id, "MANAGE_MEMBERS")
    business_service.require_operating(business)

    role = validate_role(payload.role)
    if role == config.BUSINESS_FOUNDER_ROLE:
        raise business_invalid_role("A business has a single founder.")
    _require_rank_above(actor.get("role", ""), role)

    identity = await social_service.resolve_citizen(payload.alexander_id)
    target_user_id = identity["user_id"]
    if target_user_id == actor_user_id:
        raise invalid_request("You are already part of this business.")
    await social_service.require_interactable(actor_user_id, target_user_id)

    count = await db.business_members.count_documents(
        {"business_id": business_id,
         "status": {"$in": [BusinessMemberStatus.ACTIVE.value,
                            BusinessMemberStatus.INVITED.value]}})
    if count >= config.BUSINESS_MAX_MEMBERS:
        raise business_member_limit_reached(config.BUSINESS_MAX_MEMBERS)

    salary = int(payload.salary or 0)
    if salary and salary > config.BUSINESS_MAX_SALARY_ALEX:
        raise invalid_request(
            f"A salary can be at most {config.BUSINESS_MAX_SALARY_ALEX:,} ALEX per run."
        )

    now = utcnow_iso()
    existing = await db.business_members.find_one(
        {"business_id": business_id, "user_id": target_user_id})
    if existing:
        if existing.get("status") in (BusinessMemberStatus.ACTIVE.value,
                                      BusinessMemberStatus.INVITED.value,
                                      BusinessMemberStatus.ON_LEAVE.value):
            raise business_member_exists()
        # A previous employment record is re-invited, never duplicated.
        await db.business_members.update_one(
            {"_id": existing["_id"]},
            {"$set": {"role": role, "title": payload.title, "salary": str(salary),
                      "status": BusinessMemberStatus.INVITED.value,
                      "invited_by_user_id": actor_user_id, "invited_at": now,
                      "left_at": None, "updated_at": now}},
        )
        member_id = existing["_id"]
    else:
        member = BusinessMember(
            business_id=business_id, user_id=target_user_id,
            alexander_id=identity.get("alexander_id"), role=role, title=payload.title,
            status=BusinessMemberStatus.INVITED.value, salary=str(salary),
            invited_by_user_id=actor_user_id, invited_at=now,
        )
        try:
            await db.business_members.insert_one(member.to_mongo())
        except DuplicateKeyError:
            raise business_member_exists()
        member_id = member.id

    await business_service.record_event(
        business_id, BusinessEventType.MEMBER_INVITED.value, actor_user_id=actor_user_id,
        target_user_id=target_user_id,
        message=f"Invited {identity.get('alexander_id')} as {role}",
        metadata={"member_id": member_id, "role": role, "salary": str(salary)},
    )
    await audit_service.record("BUSINESS_MEMBER_INVITED", actor_user_id=actor_user_id,
                               target_user_id=target_user_id,
                               metadata={"business_id": business_id, "role": role}, ip=ip)
    await business_service.notify(
        target_user_id,
        f"{business.get('name')} invited you to join as "
        f"{business_service.role_definition(role).get('label')}.",
        event_key=f"BUSINESS_INVITE:{member_id}", business_id=business_id,
        actor_user_id=actor_user_id,
    )
    await business_service.refresh_metrics(business_id)
    return {"member_id": member_id, "status": BusinessMemberStatus.INVITED.value,
            "role": role, "alexander_id": identity.get("alexander_id")}


async def respond_to_invite(user_id: str, member_id: str, accept: bool,
                            ip: str | None = None) -> dict:
    member = await db.business_members.find_one({"_id": member_id})
    if not member or member.get("user_id") != user_id \
            or member.get("status") != BusinessMemberStatus.INVITED.value:
        raise business_member_not_found()
    business = await business_service.require(member["business_id"])
    now = utcnow_iso()

    if not accept:
        await db.business_members.update_one(
            {"_id": member_id},
            {"$set": {"status": BusinessMemberStatus.RESIGNED.value, "left_at": now,
                      "updated_at": now}},
        )
        await business_service.record_event(
            business["_id"], BusinessEventType.MEMBER_LEFT.value, actor_user_id=user_id,
            message=f"{member.get('alexander_id')} declined an invitation",
            metadata={"member_id": member_id},
        )
        await business_service.refresh_metrics(business["_id"])
        return {"member_id": member_id, "status": BusinessMemberStatus.RESIGNED.value}

    await db.business_members.update_one(
        {"_id": member_id},
        {"$set": {"status": BusinessMemberStatus.ACTIVE.value, "joined_at": now,
                  "updated_at": now}},
    )
    await career_service.ensure_career(user_id)
    await business_service.add_xp(business["_id"], config.BUSINESS_XP["MEMBER_HIRED"],
                                  reason="MEMBER_HIRED")
    await business_service.record_event(
        business["_id"], BusinessEventType.MEMBER_JOINED.value, actor_user_id=user_id,
        target_user_id=user_id,
        message=f"{member.get('alexander_id')} joined as {member.get('role')}",
        metadata={"member_id": member_id, "role": member.get("role")},
    )
    await audit_service.record("BUSINESS_MEMBER_JOINED", actor_user_id=user_id,
                               metadata={"business_id": business["_id"],
                                         "role": member.get("role")}, ip=ip)
    await business_service.notify_owners(
        business["_id"], f"{member.get('alexander_id')} joined {business.get('name')}.",
        event_key=f"BUSINESS_MEMBER_JOINED:{member_id}", actor_user_id=user_id,
        skip_user_id=user_id,
    )
    await business_service.public_activity(
        business["_id"], user_id, "BUSINESS_MEMBER_JOINED",
        f"Joined {business.get('name')}", {"business_id": business["_id"]},
    )
    await business_service.refresh_metrics(business["_id"])
    return {"member_id": member_id, "status": BusinessMemberStatus.ACTIVE.value,
            "business_id": business["_id"]}


async def update_member(business_id: str, actor_user_id: str, member_id: str, payload,
                        ip: str | None = None) -> dict:
    business_service.limit("BUSINESS_MEMBER", actor_user_id)
    business, actor = await business_service.require_permission(
        business_id, actor_user_id, "MANAGE_MEMBERS")
    member = await db.business_members.find_one({"_id": member_id, "business_id": business_id})
    if not member:
        raise business_member_not_found()
    if member.get("role") == config.BUSINESS_FOUNDER_ROLE:
        raise business_forbidden("The founder role is changed through ownership transfer.")
    if _rank(member.get("role", "")) >= _rank(actor.get("role", "")) \
            and actor.get("role") != config.BUSINESS_FOUNDER_ROLE:
        raise business_forbidden("You cannot manage a member at or above your own role.")

    updates: dict = {"updated_at": utcnow_iso()}
    if payload.role is not None:
        role = validate_role(payload.role)
        if role == config.BUSINESS_FOUNDER_ROLE:
            raise business_invalid_role("A business has a single founder.")
        _require_rank_above(actor.get("role", ""), role)
        updates["role"] = role
    if payload.title is not None:
        updates["title"] = " ".join(str(payload.title).split())[
            :config.CAREER_TITLE_MAX_LENGTH] or None
    if payload.salary is not None:
        salary = int(payload.salary or 0)
        if salary > config.BUSINESS_MAX_SALARY_ALEX:
            raise invalid_request(
                f"A salary can be at most {config.BUSINESS_MAX_SALARY_ALEX:,} ALEX per run."
            )
        updates["salary"] = str(salary)
    if payload.status is not None:
        status = payload.status.upper()
        if status not in (BusinessMemberStatus.ACTIVE.value,
                          BusinessMemberStatus.ON_LEAVE.value,
                          BusinessMemberStatus.TERMINATED.value):
            raise invalid_request("Choose a valid employment status.")
        updates["status"] = status
        if status == BusinessMemberStatus.TERMINATED.value:
            updates["left_at"] = utcnow_iso()

    await db.business_members.update_one({"_id": member_id}, {"$set": updates})
    await business_service.record_event(
        business_id, BusinessEventType.MEMBER_ROLE_CHANGED.value, actor_user_id=actor_user_id,
        target_user_id=member["user_id"],
        message=f"Updated {member.get('alexander_id')}",
        metadata={"member_id": member_id,
                  "changes": sorted(k for k in updates if k != "updated_at")},
    )
    await audit_service.record("BUSINESS_MEMBER_UPDATED", actor_user_id=actor_user_id,
                               target_user_id=member["user_id"],
                               metadata={"business_id": business_id,
                                         "member_id": member_id}, ip=ip)
    await business_service.notify(
        member["user_id"], f"Your role at {business.get('name')} was updated.",
        event_key=f"BUSINESS_MEMBER_UPDATE:{member_id}:{utcnow_iso()}",
        business_id=business_id, actor_user_id=actor_user_id,
    )
    await business_service.refresh_metrics(business_id)
    return {"member_id": member_id, "updated": True}


async def end_employment(business_id: str, actor_user_id: str, member_id: str,
                         ip: str | None = None) -> dict:
    """A member resigns, or an authorized member ends someone's employment."""
    member = await db.business_members.find_one({"_id": member_id, "business_id": business_id})
    if not member:
        raise business_member_not_found()
    self_service = member["user_id"] == actor_user_id
    if not self_service:
        _business, actor = await business_service.require_permission(
            business_id, actor_user_id, "MANAGE_MEMBERS")
        if _rank(member.get("role", "")) >= _rank(actor.get("role", "")) \
                and actor.get("role") != config.BUSINESS_FOUNDER_ROLE:
            raise business_forbidden("You cannot manage a member at or above your own role.")
    else:
        await business_service.require_permission(business_id, actor_user_id)
    if member.get("role") == config.BUSINESS_FOUNDER_ROLE:
        raise business_forbidden(
            "The founder cannot leave. Transfer ownership or close the business."
        )

    open_orders = await db.work_orders.count_documents(
        {"employer_business_id": business_id, "worker_user_id": member["user_id"],
         "status": {"$in": ["IN_PROGRESS", "SUBMITTED"]}})
    if open_orders:
        raise business_invalid_state("Settle this citizen's active engagements first.")

    now = utcnow_iso()
    status = BusinessMemberStatus.RESIGNED.value if self_service \
        else BusinessMemberStatus.TERMINATED.value
    await db.business_members.update_one(
        {"_id": member_id},
        {"$set": {"status": status, "left_at": now, "salary": "0", "updated_at": now}},
    )
    await business_service.record_event(
        business_id, BusinessEventType.MEMBER_LEFT.value, actor_user_id=actor_user_id,
        target_user_id=member["user_id"],
        message=f"{member.get('alexander_id')} left the business",
        metadata={"member_id": member_id, "status": status},
    )
    await audit_service.record("BUSINESS_MEMBER_LEFT", actor_user_id=actor_user_id,
                               target_user_id=member["user_id"],
                               metadata={"business_id": business_id, "status": status}, ip=ip)
    await business_service.refresh_metrics(business_id)
    return {"member_id": member_id, "status": status}


async def set_member_privacy(business_id: str, user_id: str, show_publicly: bool) -> dict:
    member = await db.business_members.find_one(
        {"business_id": business_id, "user_id": user_id})
    if not member:
        raise business_member_not_found()
    await db.business_members.update_one(
        {"_id": member["_id"]},
        {"$set": {"show_publicly": bool(show_publicly), "updated_at": utcnow_iso()}},
    )
    return {"member_id": member["_id"], "show_publicly": bool(show_publicly)}


# ---------------------------------------------------------------------------
# Team views
# ---------------------------------------------------------------------------

def _member_view(doc: dict, *, include_salary: bool) -> dict:
    view = {
        "member_id": doc["_id"],
        "alexander_id": doc.get("alexander_id"),
        "role": doc.get("role"),
        "role_label": business_service.role_definition(doc.get("role", "")).get("label"),
        "title": doc.get("title"),
        "status": doc.get("status"),
        "work_completed": doc.get("work_completed", 0),
        "joined_at": doc.get("joined_at"),
        "show_publicly": bool(doc.get("show_publicly", True)),
    }
    if include_salary:
        view["salary"] = doc.get("salary", "0")
        view["total_paid"] = doc.get("total_paid", "0")
    return view


async def team(business_id: str, user_id: str) -> dict:
    """Internal roster for authorized members."""
    _business, member = await business_service.require_permission(business_id, user_id)
    permissions = business_service.effective_permissions(member)
    docs = await db.business_members.find({"business_id": business_id}).to_list(
        config.BUSINESS_MAX_MEMBERS)
    include_salary = "VIEW_FINANCE" in permissions or "RUN_PAYROLL" in permissions
    active = [d for d in docs if d.get("status") in (BusinessMemberStatus.ACTIVE.value,
                                                     BusinessMemberStatus.ON_LEAVE.value)]
    invited = [d for d in docs if d.get("status") == BusinessMemberStatus.INVITED.value]
    former = [d for d in docs if d.get("status") in (BusinessMemberStatus.RESIGNED.value,
                                                     BusinessMemberStatus.TERMINATED.value)]
    return {
        "items": [_member_view(d, include_salary=include_salary) for d in active],
        "invited": [_member_view(d, include_salary=include_salary) for d in invited],
        "former": [_member_view(d, include_salary=False) for d in former],
        "roles": [
            {"role": role, "label": definition["label"], "rank": definition["rank"],
             "owner": bool(definition.get("owner")),
             "permissions": definition["permissions"]}
            for role, definition in config.BUSINESS_ROLES.items()
        ],
        "can_manage": "MANAGE_MEMBERS" in permissions,
    }


async def public_team(business_id: str, viewer_user_id: str | None,
                      include_private: bool = False) -> dict:
    """Public roster with Phase 5 citizen privacy applied on top.

    A citizen who is not discoverable, whose profile is private, who has opted
    out of public listing, or who is blocked by/blocking the viewer is counted
    but never identified.
    """
    docs = await db.business_members.find(
        {"business_id": business_id, "status": {"$in": [BusinessMemberStatus.ACTIVE.value,
                                                        BusinessMemberStatus.ON_LEAVE.value]}}
    ).to_list(config.BUSINESS_MAX_MEMBERS)
    blocked: set[str] = set()
    if viewer_user_id:
        blocked = await social_service.blocked_user_ids(viewer_user_id)

    items: list[dict] = []
    hidden = 0
    for doc in docs:
        member_user_id = doc["user_id"]
        if member_user_id in blocked:
            hidden += 1
            continue
        if not include_private:
            if not doc.get("show_publicly", True):
                hidden += 1
                continue
            visible = await citizen_service.is_discoverable(member_user_id, viewer_user_id)
            if not visible and member_user_id != viewer_user_id:
                hidden += 1
                continue
        items.append({
            "alexander_id": doc.get("alexander_id"),
            "role": doc.get("role"),
            "role_label": business_service.role_definition(doc.get("role", "")).get("label"),
            "title": doc.get("title"),
            "joined_at": doc.get("joined_at"),
        })
    items.sort(key=lambda m: -_rank(m.get("role", "")))
    return {"items": items, "count": len(docs), "hidden": hidden}


async def my_employment(user_id: str) -> dict:
    """"My Companies" — employment history without duplicating career logic."""
    docs = await db.business_members.find({"user_id": user_id}).sort("created_at", -1) \
        .to_list(200)
    items: list[dict] = []
    for doc in docs:
        business = await business_service.get(doc["business_id"])
        if not business:
            continue
        items.append({
            "member_id": doc["_id"],
            "business_id": business["_id"],
            "business_name": business.get("name"),
            "business_code": business.get("business_code"),
            "logo_url": (business.get("logo") or {}).get("url"),
            "category": business.get("category"),
            "city": (business.get("headquarters") or {}).get("city_name"),
            "role": doc.get("role"),
            "role_label": business_service.role_definition(doc.get("role", "")).get("label"),
            "title": doc.get("title"),
            "status": doc.get("status"),
            "salary": doc.get("salary", "0"),
            "total_paid": doc.get("total_paid", "0"),
            "work_completed": doc.get("work_completed", 0),
            "joined_at": doc.get("joined_at"),
            "left_at": doc.get("left_at"),
            "show_publicly": bool(doc.get("show_publicly", True)),
        })
    current = [i for i in items if i["status"] in ("ACTIVE", "ON_LEAVE")]
    return {
        "current": current,
        "history": [i for i in items if i["status"] in ("RESIGNED", "TERMINATED")],
        "invites": [i for i in items if i["status"] == "INVITED"],
        "summary": {
            "companies": len(current),
            "total_earned_from_businesses": str(
                sum(int(i.get("total_paid", "0") or 0) for i in items)),
            "work_completed": sum(int(i.get("work_completed", 0) or 0) for i in items),
        },
    }


# ---------------------------------------------------------------------------
# Fictional ownership
# ---------------------------------------------------------------------------

def _percent(units: int) -> float:
    return round((int(units) * 100) / config.BUSINESS_OWNERSHIP_UNITS_TOTAL, 2)


async def _active_ownership(business_id: str) -> list[dict]:
    return await db.business_ownership.find(
        {"business_id": business_id, "status": "ACTIVE", "units": {"$gt": 0}}
    ).to_list(200)


async def _validate_total(business_id: str):
    holders = await _active_ownership(business_id)
    total = sum(int(h.get("units", 0)) for h in holders)
    if total != config.BUSINESS_OWNERSHIP_UNITS_TOTAL:
        raise business_invalid_ownership(
            "Business ownership must always total 100%."
        )


async def ownership_view(business_id: str, user_id: str) -> dict:
    _business, member = await business_service.require_permission(business_id, user_id)
    holders = await db.business_ownership.find({"business_id": business_id}).to_list(200)
    pending = await db.business_transfers.find_one(
        {"business_id": business_id, "status": "PENDING"})
    return {
        "units_total": config.BUSINESS_OWNERSHIP_UNITS_TOTAL,
        "holders": [
            {"holder_alexander_id": h.get("holder_alexander_id"),
             "units": int(h.get("units", 0)), "percent": _percent(h.get("units", 0)),
             "role": h.get("role"), "status": h.get("status"),
             "acquired_at": h.get("acquired_at"),
             "transferred_at": h.get("transferred_at"),
             "is_me": h.get("holder_user_id") == user_id}
            for h in sorted(holders, key=lambda h: -int(h.get("units", 0)))
        ],
        "can_manage": "MANAGE_OWNERSHIP" in business_service.effective_permissions(member),
        "can_transfer": "TRANSFER_OWNERSHIP" in business_service.effective_permissions(member),
        "pending_transfer": {
            "transfer_id": pending["_id"], "to_alexander_id": pending.get("to_alexander_id"),
            "units": pending.get("units"), "include_control": pending.get("include_control"),
            "created_at": pending.get("created_at"),
        } if pending else None,
        "note": "Ownership units are fictional Alexander game mechanics, not securities.",
    }


async def grant_ownership(business_id: str, actor_user_id: str, payload,
                          ip: str | None = None) -> dict:
    """Founder grants part of their own stake to an existing team member."""
    business, actor = await business_service.require_permission(
        business_id, actor_user_id, "MANAGE_OWNERSHIP")
    identity = await social_service.resolve_citizen(payload.alexander_id)
    target_user_id = identity["user_id"]
    if target_user_id == actor_user_id:
        raise invalid_request("You already hold this stake.")

    member = await db.business_members.find_one(
        {"business_id": business_id, "user_id": target_user_id,
         "status": BusinessMemberStatus.ACTIVE.value})
    if not member:
        raise business_member_not_found()

    role = validate_role(payload.role or "CO_FOUNDER")
    if role == config.BUSINESS_FOUNDER_ROLE:
        raise business_invalid_role("A business has a single founder.")

    units = int(payload.units)
    holder = await db.business_ownership.find_one(
        {"business_id": business_id, "holder_user_id": actor_user_id})
    holder_units = int((holder or {}).get("units", 0))
    if units >= holder_units:
        raise business_invalid_ownership("Keep at least some ownership of your business.")

    now = utcnow_iso()
    await db.business_ownership.update_one(
        {"_id": holder["_id"]},
        {"$set": {"units": holder_units - units, "updated_at": now}},
    )
    existing = await db.business_ownership.find_one(
        {"business_id": business_id, "holder_user_id": target_user_id})
    if existing:
        await db.business_ownership.update_one(
            {"_id": existing["_id"]},
            {"$set": {"units": int(existing.get("units", 0)) + units, "status": "ACTIVE",
                      "role": role, "updated_at": now}},
        )
    else:
        record = BusinessOwnership(
            business_id=business_id, holder_user_id=target_user_id,
            holder_alexander_id=identity.get("alexander_id"), units=units, role=role,
            status="ACTIVE", acquired_at=now,
        )
        await db.business_ownership.insert_one(record.to_mongo())

    await db.business_members.update_one(
        {"_id": member["_id"]}, {"$set": {"role": role, "updated_at": now}})
    await _validate_total(business_id)

    await business_service.record_event(
        business_id, BusinessEventType.OWNERSHIP_GRANTED.value, actor_user_id=actor_user_id,
        target_user_id=target_user_id,
        message=f"{_percent(units)}% granted to {identity.get('alexander_id')}",
        metadata={"units": units, "role": role},
    )
    await audit_service.record("BUSINESS_OWNERSHIP_GRANTED", actor_user_id=actor_user_id,
                               target_user_id=target_user_id,
                               metadata={"business_id": business_id, "units": units,
                                         "role": role}, ip=ip)
    await business_service.notify(
        target_user_id,
        f"You now hold {_percent(units)}% of {business.get('name')}.",
        event_key=f"BUSINESS_OWNERSHIP:{business_id}:{target_user_id}:{now}",
        business_id=business_id, actor_user_id=actor_user_id,
    )
    return await ownership_view(business_id, actor_user_id)


async def request_transfer(business_id: str, actor_user_id: str, payload,
                           ip: str | None = None) -> dict:
    """Starts a consent-based ownership transfer. Nothing moves until accepted."""
    if not config.FEATURE_FLAGS.get("BUSINESS_OWNERSHIP_TRANSFER_ENABLED"):
        raise business_invalid_state("Ownership transfer is not available right now.")
    business, _actor = await business_service.require_permission(
        business_id, actor_user_id, "TRANSFER_OWNERSHIP")
    if await db.business_transfers.find_one({"business_id": business_id, "status": "PENDING"}):
        raise business_transfer_pending()

    open_orders = await db.work_orders.count_documents(
        {"employer_business_id": business_id,
         "status": {"$in": ["IN_PROGRESS", "SUBMITTED", "REJECTED"]}})
    if open_orders:
        from ..errors import business_has_open_escrow
        raise business_has_open_escrow()

    identity = await social_service.resolve_citizen(payload.alexander_id)
    target_user_id = identity["user_id"]
    if target_user_id == actor_user_id:
        raise invalid_request("You already own this business.")
    await social_service.require_interactable(actor_user_id, target_user_id)
    if not await db.wallets.find_one({"user_id": target_user_id, "status": "ACTIVE"},
                                     {"_id": 1}):
        raise invalid_request("That citizen cannot receive a business yet.")

    holder = await db.business_ownership.find_one(
        {"business_id": business_id, "holder_user_id": actor_user_id})
    holder_units = int((holder or {}).get("units", 0))
    units = int(payload.units or holder_units)
    if units <= 0 or units > holder_units:
        raise business_invalid_ownership("You cannot transfer more than you hold.")

    transfer = BusinessOwnershipTransfer(
        business_id=business_id, from_user_id=actor_user_id, to_user_id=target_user_id,
        to_alexander_id=identity.get("alexander_id"), units=units,
        include_control=bool(payload.include_control), status="PENDING",
        message=" ".join((payload.message or "").split())[:500] or None,
    )
    await db.business_transfers.insert_one(transfer.to_mongo())
    await business_service.record_event(
        business_id, BusinessEventType.OWNERSHIP_TRANSFER_REQUESTED.value,
        actor_user_id=actor_user_id, target_user_id=target_user_id,
        message=f"Ownership transfer offered to {identity.get('alexander_id')}",
        metadata={"transfer_id": transfer.id, "units": units,
                  "include_control": bool(payload.include_control)},
    )
    await audit_service.record("BUSINESS_OWNERSHIP_TRANSFER_REQUESTED",
                               actor_user_id=actor_user_id, target_user_id=target_user_id,
                               metadata={"business_id": business_id,
                                         "transfer_id": transfer.id, "units": units}, ip=ip)
    await business_service.notify(
        target_user_id,
        f"You were offered {_percent(units)}% of {business.get('name')}.",
        event_key=f"BUSINESS_TRANSFER:{transfer.id}", business_id=business_id,
        actor_user_id=actor_user_id,
    )
    return {"transfer_id": transfer.id, "status": "PENDING", "units": units,
            "percent": _percent(units)}


async def respond_to_transfer(user_id: str, transfer_id: str, accept: bool,
                              ip: str | None = None) -> dict:
    transfer = await db.business_transfers.find_one({"_id": transfer_id})
    if not transfer or transfer.get("status") != "PENDING" \
            or transfer.get("to_user_id") != user_id:
        raise business_transfer_not_found()
    business = await business_service.require(transfer["business_id"])
    business_id = business["_id"]
    now = utcnow_iso()

    if not accept:
        await db.business_transfers.update_one(
            {"_id": transfer_id},
            {"$set": {"status": "DECLINED", "responded_at": now, "updated_at": now}},
        )
        await business_service.notify(
            transfer["from_user_id"],
            f"Your ownership offer for {business.get('name')} was declined.",
            event_key=f"BUSINESS_TRANSFER_DECLINED:{transfer_id}", business_id=business_id,
            actor_user_id=user_id,
        )
        return {"transfer_id": transfer_id, "status": "DECLINED"}

    units = int(transfer.get("units", 0))
    from_holder = await db.business_ownership.find_one(
        {"business_id": business_id, "holder_user_id": transfer["from_user_id"]})
    if not from_holder or int(from_holder.get("units", 0)) < units:
        raise business_invalid_ownership("This stake is no longer available.")

    remaining = int(from_holder.get("units", 0)) - units
    # Records are never deleted: history is preserved on both sides.
    await db.business_ownership.update_one(
        {"_id": from_holder["_id"]},
        {"$set": {"units": remaining, "transferred_at": now, "updated_at": now,
                  "status": "ACTIVE" if remaining > 0 else "TRANSFERRED"}},
    )
    to_alexander_id = transfer.get("to_alexander_id")
    existing = await db.business_ownership.find_one(
        {"business_id": business_id, "holder_user_id": user_id})
    if existing:
        await db.business_ownership.update_one(
            {"_id": existing["_id"]},
            {"$set": {"units": int(existing.get("units", 0)) + units, "status": "ACTIVE",
                      "acquired_at": existing.get("acquired_at") or now, "updated_at": now}},
        )
    else:
        await db.business_ownership.insert_one(BusinessOwnership(
            business_id=business_id, holder_user_id=user_id,
            holder_alexander_id=to_alexander_id, units=units,
            role=config.BUSINESS_FOUNDER_ROLE if transfer.get("include_control")
            else "OWNER",
            status="ACTIVE", acquired_at=now,
        ).to_mongo())

    if transfer.get("include_control"):
        # Existing members are preserved; only roles move.
        await db.business_members.update_one(
            {"business_id": business_id, "user_id": transfer["from_user_id"]},
            {"$set": {"role": "CO_FOUNDER", "updated_at": now}},
        )
        member = await db.business_members.find_one(
            {"business_id": business_id, "user_id": user_id})
        if member:
            await db.business_members.update_one(
                {"_id": member["_id"]},
                {"$set": {"role": config.BUSINESS_FOUNDER_ROLE, "title": "Founder",
                          "status": BusinessMemberStatus.ACTIVE.value,
                          "joined_at": member.get("joined_at") or now, "updated_at": now}},
            )
        else:
            await seed_founder(business_id, user_id, alexander_id=to_alexander_id)
        await db.businesses.update_one(
            {"_id": business_id},
            {"$set": {"founder_user_id": user_id, "founder_alexander_id": to_alexander_id,
                      "updated_at": now}},
        )

    await db.business_transfers.update_one(
        {"_id": transfer_id},
        {"$set": {"status": "ACCEPTED", "responded_at": now, "updated_at": now}},
    )
    await _validate_total(business_id)
    await business_service.record_event(
        business_id, BusinessEventType.OWNERSHIP_TRANSFERRED.value, actor_user_id=user_id,
        target_user_id=transfer["from_user_id"],
        message=f"{_percent(units)}% transferred to {to_alexander_id}",
        metadata={"transfer_id": transfer_id, "units": units,
                  "include_control": bool(transfer.get("include_control"))},
    )
    await audit_service.record("BUSINESS_OWNERSHIP_TRANSFERRED", actor_user_id=user_id,
                               target_user_id=transfer["from_user_id"],
                               metadata={"business_id": business_id,
                                         "transfer_id": transfer_id, "units": units}, ip=ip)
    await business_service.notify(
        transfer["from_user_id"],
        f"{to_alexander_id} accepted ownership of {business.get('name')}.",
        event_key=f"BUSINESS_TRANSFER_ACCEPTED:{transfer_id}", business_id=business_id,
        actor_user_id=user_id,
    )
    await business_service.refresh_metrics(business_id)
    return {"transfer_id": transfer_id, "status": "ACCEPTED", "business_id": business_id}


async def my_transfers(user_id: str) -> dict:
    docs = await db.business_transfers.find(
        {"to_user_id": user_id, "status": "PENDING"}).sort("created_at", -1).to_list(20)
    items = []
    for doc in docs:
        business = await business_service.get(doc["business_id"]) or {}
        items.append({
            "transfer_id": doc["_id"],
            "business_id": doc["business_id"],
            "business_name": business.get("name"),
            "business_code": business.get("business_code"),
            "units": doc.get("units"),
            "percent": _percent(doc.get("units", 0)),
            "include_control": doc.get("include_control"),
            "message": doc.get("message"),
            "created_at": doc.get("created_at"),
        })
    return {"items": items}
