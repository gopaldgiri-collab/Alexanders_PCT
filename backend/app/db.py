import os

from motor.motor_asyncio import AsyncIOMotorClient

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]


async def _unique_partial_index(collection, field: str):
    """Unique only for documents where the field is a string.

    A `sparse` unique index still indexes explicit nulls, so two documents with
    `field: None` would collide. A partial filter avoids that entirely.
    """
    name = f"{field}_unique_partial"
    info = await collection.index_information()
    for existing_name, existing in info.items():
        keys = existing.get("key") or []
        if existing_name != name and len(keys) == 1 and keys[0][0] == field:
            await collection.drop_index(existing_name)
    await collection.create_index(
        field, name=name, unique=True,
        partialFilterExpression={field: {"$type": "string"}},
    )


async def ensure_indexes():
    await _unique_partial_index(db.users, "email")
    await _unique_partial_index(db.users, "google_id")
    await db.users.create_index("status")

    await db.alexander_identities.create_index("alexander_id", unique=True)
    await db.alexander_identities.create_index("user_id", unique=True)

    await db.media.create_index("storage_path", unique=True)

    await db.avatars.create_index("user_id", unique=True)
    await db.onboarding.create_index("user_id", unique=True)
    await db.settings.create_index("user_id", unique=True)

    # Guarantees a single INITIAL_PLAYER_ALLOCATION per user.
    await db.alex_allocations.create_index(
        [("user_id", 1), ("allocation_type", 1)], unique=True
    )

    # Phase 2 — economy: one primary ALEX wallet per user, per currency.
    await db.wallets.create_index([("user_id", 1), ("currency", 1)], unique=True)
    await db.wallets.create_index("status")

    await db.transactions.create_index("idempotency_key", unique=True)
    await _unique_partial_index(db.transactions, "reverses_transaction_id")
    await db.transactions.create_index([("sender_user_id", 1), ("created_at", -1)])
    await db.transactions.create_index([("receiver_user_id", 1), ("created_at", -1)])
    await db.transactions.create_index([("status", 1), ("created_at", -1)])
    await db.transactions.create_index([("created_at", -1)])

    await db.ledger_entries.create_index(
        [("transaction_id", 1), ("wallet_id", 1), ("direction", 1)], unique=True
    )
    await db.ledger_entries.create_index([("wallet_id", 1), ("created_at", -1)])
    await db.ledger_entries.create_index([("user_id", 1), ("created_at", -1)])

    await db.audit_logs.create_index([("created_at", -1)])
    await db.audit_logs.create_index("actor_user_id")

    # Phase 3 — assets, ownership, marketplace
    await db.assets.create_index("asset_code", unique=True)
    await _unique_partial_index(db.assets, "seed_key")
    await db.assets.create_index([("category", 1), ("status", 1)])
    await db.assets.create_index("owner_user_id")
    await db.assets.create_index([("current_value", 1)])
    await db.assets.create_index([("created_at", -1)])

    await db.ownerships.create_index([("asset_id", 1), ("transfer_number", 1)], unique=True)
    await db.ownerships.create_index([("owner_user_id", 1), ("status", 1)])

    # At most one ACTIVE listing per asset, enforced by the database.
    await db.listings.create_index(
        "asset_id", name="asset_active_listing_unique", unique=True,
        partialFilterExpression={"status": "ACTIVE"},
    )
    await db.listings.create_index([("status", 1), ("created_at", -1)])
    await db.listings.create_index("seller_user_id")

    await db.orders.create_index("idempotency_key", unique=True)
    await db.orders.create_index([("buyer_user_id", 1), ("created_at", -1)])
    await db.orders.create_index([("seller_user_id", 1), ("created_at", -1)])
    await db.orders.create_index([("status", 1), ("created_at", -1)])

    await db.locations.create_index("slug", unique=True)
    await db.counters.create_index("name", unique=True)

    # Phase 4 — world hierarchy, citizen location, travel, visits
    await db.countries.create_index("code", unique=True)
    await db.countries.create_index("country_code", unique=True)
    await db.regions.create_index("code", unique=True)
    await db.regions.create_index("country_id")
    await db.cities.create_index("code", unique=True)
    await db.cities.create_index("city_code", unique=True)
    await db.cities.create_index([("country_id", 1), ("status", 1)])
    await db.districts.create_index("code", unique=True)
    await db.districts.create_index([("city_id", 1), ("status", 1)])
    await db.places.create_index("code", unique=True)
    await db.places.create_index([("city_id", 1), ("place_type", 1)])
    await db.places.create_index("district_id")
    await db.buildings.create_index("code", unique=True)
    await db.buildings.create_index([("city_id", 1), ("status", 1)])
    await db.buildings.create_index("district_id")

    await db.assets.create_index("location.city_id")
    await db.assets.create_index("location.country_id")
    await db.assets.create_index("location.building_id")

    await db.citizen_world.create_index("user_id", unique=True)
    await db.citizen_world.create_index("current_city_id")
    await db.citizen_world.create_index("home_asset_id")

    await db.travels.create_index([("user_id", 1), ("created_at", -1)])
    await db.travels.create_index("status")
    await db.visits.create_index([("user_id", 1), ("city_id", 1)], unique=True)

    # Phase 5 — digital society: profiles, relationships, messaging, notifications
    await db.citizen_profiles.create_index("user_id", unique=True)
    await db.citizen_profiles.create_index("digital_title")
    await db.citizen_profiles.create_index([("last_seen_at", -1)])

    # One relationship record per (actor, target, kind): duplicate active
    # requests are impossible at the database level.
    await db.relationships.create_index(
        [("kind", 1), ("actor_user_id", 1), ("target_user_id", 1)], unique=True
    )
    # A pair can only ever hold a single connection record.
    await db.relationships.create_index(
        "pair", name="connection_pair_unique", unique=True,
        partialFilterExpression={"kind": {"$eq": "CONNECTION"}},
    )
    await db.relationships.create_index([("kind", 1), ("target_user_id", 1), ("status", 1)])
    await db.relationships.create_index([("kind", 1), ("actor_user_id", 1), ("status", 1)])
    await db.relationships.create_index([("status", 1), ("created_at", -1)])

    await db.conversations.create_index("pair", unique=True)
    await db.conversations.create_index([("participant_user_ids", 1), ("last_message_at", -1)])

    await db.messages.create_index([("conversation_id", 1), ("created_at", -1)])
    await db.messages.create_index([("sender_user_id", 1), ("created_at", -1)])
    await db.messages.create_index([("created_at", -1)])
    await db.messages.create_index(
        [("conversation_id", 1), ("sender_user_id", 1), ("client_reference", 1)],
        name="message_idempotency_unique", unique=True,
        partialFilterExpression={"client_reference": {"$type": "string"}},
    )

    await db.conversation_read_states.create_index(
        [("conversation_id", 1), ("user_id", 1)], unique=True
    )

    await db.notifications.create_index([("recipient_user_id", 1), ("created_at", -1)])
    await db.notifications.create_index([("recipient_user_id", 1), ("read", 1)])
    await _unique_partial_index(db.notifications, "event_key")

    await db.activity_events.create_index([("actor_user_id", 1), ("created_at", -1)])
    await db.activity_events.create_index([("visibility", 1), ("created_at", -1)])
    await db.activity_events.create_index([("created_at", -1)])

    await db.reports.create_index([("status", 1), ("created_at", -1)])
    await db.reports.create_index([("reporter_user_id", 1), ("created_at", -1)])
    await db.reports.create_index([("reported_user_id", 1), ("created_at", -1)])

    await db.citizen_badges.create_index([("user_id", 1), ("badge_code", 1)], unique=True)
    await db.citizen_badges.create_index("badge_code")

    # Phase 6 — digital work, skills, earning and creation
    await db.career_profiles.create_index("user_id", unique=True)
    await db.career_profiles.create_index([("total_xp", -1)])
    await db.citizen_skills.create_index([("user_id", 1), ("skill_code", 1)], unique=True)
    await db.citizen_skills.create_index([("skill_code", 1), ("xp", -1)])

    await db.work_listings.create_index([("status", 1), ("created_at", -1)])
    await db.work_listings.create_index([("employer_user_id", 1), ("status", 1)])
    await db.work_listings.create_index([("skills", 1), ("status", 1)])
    await db.work_listings.create_index([("city_id", 1), ("status", 1)])
    await db.work_listings.create_index([("work_type", 1), ("status", 1)])

    await db.work_applications.create_index(
        [("listing_id", 1), ("worker_user_id", 1)], unique=True
    )
    await db.work_applications.create_index([("worker_user_id", 1), ("created_at", -1)])
    await db.work_applications.create_index([("employer_user_id", 1), ("status", 1)])

    await db.work_orders.create_index([("worker_user_id", 1), ("status", 1)])
    await db.work_orders.create_index([("employer_user_id", 1), ("status", 1)])
    await db.work_orders.create_index("listing_id")
    await db.work_orders.create_index([("created_at", -1)])

    await db.work_reviews.create_index(
        [("work_order_id", 1), ("reviewer_user_id", 1)], unique=True
    )
    await db.work_reviews.create_index([("reviewee_user_id", 1), ("created_at", -1)])

    await db.learning_completions.create_index(
        [("user_id", 1), ("activity_code", 1)], unique=True
    )
    await db.challenge_completions.create_index(
        [("user_id", 1), ("challenge_code", 1), ("period_key", 1)], unique=True
    )
    await db.citizen_achievements.create_index(
        [("user_id", 1), ("achievement_code", 1)], unique=True
    )

    await db.digital_products.create_index([("status", 1), ("published_at", -1)])
    await db.digital_products.create_index([("creator_user_id", 1), ("status", 1)])
    await db.digital_products.create_index([("product_type", 1), ("status", 1)])
    await db.digital_products.create_index([("sales_count", -1)])
    await db.digital_product_orders.create_index(
        [("product_id", 1), ("buyer_user_id", 1)], unique=True
    )
    await db.digital_product_orders.create_index([("creator_user_id", 1), ("created_at", -1)])
    await db.digital_product_orders.create_index([("buyer_user_id", 1), ("created_at", -1)])

    # Phase 7 — digital business, entrepreneurship and organizations.
    # Business ALEX lives in the wallets/transactions/ledger collections above:
    # nothing here stores a balance.
    await db.businesses.create_index("business_code", unique=True)
    await db.businesses.create_index("name_normalized", unique=True)
    await db.businesses.create_index([("status", 1), ("created_at", -1)])
    await db.businesses.create_index([("category", 1), ("status", 1)])
    await db.businesses.create_index([("founder_user_id", 1), ("status", 1)])
    await db.businesses.create_index([("headquarters.city_id", 1), ("status", 1)])
    await db.businesses.create_index("headquarters.country_id")
    await db.businesses.create_index("headquarters.building_id")
    await db.businesses.create_index([("reputation_score", -1)])
    await db.businesses.create_index([("level", -1), ("xp", -1)])
    await db.businesses.create_index([("work_open_count", -1)])

    # One membership record per (business, citizen) — duplicate invitations and
    # duplicate employment are impossible at the database level.
    await db.business_members.create_index([("business_id", 1), ("user_id", 1)], unique=True)
    await db.business_members.create_index([("user_id", 1), ("status", 1)])
    await db.business_members.create_index([("business_id", 1), ("status", 1), ("role", 1)])

    await db.business_ownership.create_index(
        [("business_id", 1), ("holder_user_id", 1)], unique=True
    )
    await db.business_ownership.create_index([("holder_user_id", 1), ("status", 1)])

    await db.business_events.create_index([("business_id", 1), ("created_at", -1)])
    await db.business_events.create_index([("event_type", 1), ("created_at", -1)])

    await db.business_financial_records.create_index([("business_id", 1), ("created_at", -1)])
    await db.business_financial_records.create_index([("business_id", 1), ("record_type", 1)])
    await _unique_partial_index(db.business_financial_records, "transaction_id")

    await db.business_payroll_runs.create_index([("business_id", 1), ("created_at", -1)])
    await db.business_payroll_runs.create_index("status")

    await db.business_achievements.create_index(
        [("business_id", 1), ("achievement_code", 1)], unique=True
    )

    await db.business_transfers.create_index([("business_id", 1), ("status", 1)])
    await db.business_transfers.create_index([("to_user_id", 1), ("status", 1)])

    # Business-backed Phase 6 records (additive indexes only).
    await db.work_listings.create_index([("employer_business_id", 1), ("status", 1)])
    await db.work_orders.create_index([("employer_business_id", 1), ("status", 1)])
    await db.digital_products.create_index([("business_id", 1), ("status", 1)])
    await db.wallets.create_index("account_type")

    # Social discovery pivot — additive collections and indexes only.
    await db.citizen_profiles.create_index("interests")
    await db.citizen_profiles.create_index("looking_for")
    await db.citizen_profiles.create_index("home_city")
    await db.dating_profiles.create_index("user_id", unique=True)
    await db.dating_profiles.create_index([("enabled", 1), ("intent", 1)])
    await db.profile_interactions.create_index(
        [("kind", 1), ("actor_user_id", 1), ("target_user_id", 1), ("day", 1)], unique=True)
    await db.profile_interactions.create_index([("kind", 1), ("target_user_id", 1), ("day", -1)])
    await db.experiences.create_index([("status", 1), ("starts_at", 1)])
    await db.experiences.create_index([("host_user_id", 1), ("status", 1)])
    await db.experiences.create_index([("city_id", 1), ("status", 1)])
    await db.experiences.create_index([("category", 1), ("status", 1)])
    await db.experience_participants.create_index(
        [("experience_id", 1), ("user_id", 1)], unique=True)
    await db.experience_participants.create_index([("user_id", 1), ("status", 1)])
    await db.experience_invitations.create_index(
        [("experience_id", 1), ("invitee_user_id", 1)], unique=True)
    await db.experience_invitations.create_index([("invitee_user_id", 1), ("status", 1)])
    await db.verifications.create_index([("user_id", 1), ("kind", 1)], unique=True)
    await db.moderation_actions.create_index([("created_at", -1)])
    await db.moderation_actions.create_index([("report_id", 1), ("created_at", -1)])
    await db.reports.create_index([("reason", 1), ("status", 1)])
    await db.reports.create_index([("target_type", 1), ("status", 1)])
    await db.conversations.create_index("experience_id", sparse=True)

    await db.sessions.create_index("jti", unique=True)
    await db.sessions.create_index("user_id")
    await db.sessions.create_index("expires_at", expireAfterSeconds=0)

    await db.password_reset_tokens.create_index("token_hash", unique=True)
    await db.password_reset_tokens.create_index("expires_at", expireAfterSeconds=0)

    await db.login_attempts.create_index("identifier", unique=True)

    # Personal invites (additive).
    await db.invites.create_index("code", unique=True)
    await db.invites.create_index("user_id", unique=True)
    await db.invite_events.create_index([("code", 1), ("event", 1)])
    await db.invite_events.create_index([("code", 1), ("event", 1), ("visitor", 1)])
    await db.invite_events.create_index([("invitee_user_id", 1), ("event", 1)])
    # Daily question answers (additive): one per person per day.
    await db.daily_answers.create_index([("user_id", 1), ("day", 1)], unique=True)
    await db.daily_answers.create_index([("day", 1), ("answer", 1)])
