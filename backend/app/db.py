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

    await db.sessions.create_index("jti", unique=True)
    await db.sessions.create_index("user_id")
    await db.sessions.create_index("expires_at", expireAfterSeconds=0)

    await db.password_reset_tokens.create_index("token_hash", unique=True)
    await db.password_reset_tokens.create_index("expires_at", expireAfterSeconds=0)

    await db.login_attempts.create_index("identifier", unique=True)
