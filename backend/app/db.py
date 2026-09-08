import os

from motor.motor_asyncio import AsyncIOMotorClient

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]


async def ensure_indexes():
    await db.users.create_index("email", unique=True, sparse=True)
    await db.users.create_index("google_id", unique=True, sparse=True)
    await db.users.create_index("status")

    await db.alexander_identities.create_index("alexander_id", unique=True)
    await db.alexander_identities.create_index("user_id", unique=True)

    await db.avatars.create_index("user_id", unique=True)
    await db.wallets.create_index("user_id", unique=True)
    await db.onboarding.create_index("user_id", unique=True)
    await db.settings.create_index("user_id", unique=True)

    # Guarantees a single INITIAL_PLAYER_ALLOCATION per user.
    await db.alex_allocations.create_index(
        [("user_id", 1), ("allocation_type", 1)], unique=True
    )

    await db.audit_logs.create_index([("created_at", -1)])
    await db.audit_logs.create_index("actor_user_id")

    await db.sessions.create_index("jti", unique=True)
    await db.sessions.create_index("user_id")
    await db.sessions.create_index("expires_at", expireAfterSeconds=0)

    await db.password_reset_tokens.create_index("token_hash", unique=True)
    await db.password_reset_tokens.create_index("expires_at", expireAfterSeconds=0)

    await db.login_attempts.create_index("identifier", unique=True)
    await db.media.create_index("storage_path", unique=True)
