import logging
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

from fastapi import APIRouter, FastAPI, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from starlette.middleware.cors import CORSMiddleware  # noqa: E402

from app.db import client, ensure_indexes  # noqa: E402
from app.migrations import run_all as run_migrations  # noqa: E402
from app.world_seed import seed_world_assets  # noqa: E402
from app.world_geography_seed import seed_world_geography  # noqa: E402
from app.demo_members_seed import enrich_demo_members, seed_demo_members  # noqa: E402
from app.routers import (  # noqa: E402
    admin, assets, auth, avatar, business, marketplace, onboarding, people, platform, profile,
    invites, public, social, wallet, work, world,
)
from app.services import storage_service  # noqa: E402

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("alexander")

app = FastAPI(title="Alexander API", version="2.0.0-social")

api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"platform": "Alexanders.life", "tagline": "Meet. Connect. Date. Live.", "status": "ok"}


api_router.include_router(auth.router)
api_router.include_router(onboarding.router)
api_router.include_router(profile.router)
api_router.include_router(wallet.router)
api_router.include_router(assets.router)
api_router.include_router(marketplace.router)
api_router.include_router(world.world_router)
api_router.include_router(world.life_router)
api_router.include_router(social.citizens_router)
api_router.include_router(social.social_router)
api_router.include_router(social.conversations_router)
api_router.include_router(social.messages_router)
api_router.include_router(social.notifications_router)
api_router.include_router(social.activity_router)
api_router.include_router(work.work_router)
api_router.include_router(work.skills_router)
api_router.include_router(work.career_router)
api_router.include_router(work.learning_router)
api_router.include_router(work.challenges_router)
api_router.include_router(work.products_router)
api_router.include_router(business.router)
api_router.include_router(work.command_router)
# Social discovery pivot — people, discovery, dating, experiences, chat extensions.
api_router.include_router(people.people_router)
api_router.include_router(people.discover_router)
api_router.include_router(people.dating_router)
api_router.include_router(people.matches_router)
api_router.include_router(people.experiences_router)
api_router.include_router(people.chat_router)
api_router.include_router(avatar.router)
api_router.include_router(public.router)
api_router.include_router(invites.router)
api_router.include_router(people.safety_admin_router)
api_router.include_router(admin.router)
api_router.include_router(platform.router)
app.include_router(api_router)

allowed_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]
frontend_url = os.environ.get("FRONTEND_URL")
if frontend_url and frontend_url not in allowed_origins:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.preview\.emergentagent\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    message = first.get("msg", "Invalid request.")
    message = message.replace("Value error, ", "")
    return JSONResponse(status_code=422, content={"detail": {"code": "INVALID_REQUEST", "message": message}})


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": {"code": "INTERNAL_ERROR", "message": "Something went wrong. Please try again."}},
    )


@app.on_event("startup")
async def startup():
    await ensure_indexes()
    await run_migrations()
    await seed_world_assets()
    await seed_world_geography()
    await seed_demo_members()
    try:
        await enrich_demo_members()
    except Exception as exc:  # never block startup
        logging.getLogger('alexander.demo').error('Demo enrichment failed: %s', exc)
    try:
        storage_service.init_storage()
        logger.info("Object storage initialized")
    except Exception as exc:
        logger.error("Storage init failed: %s", exc)


@app.on_event("shutdown")
async def shutdown():
    client.close()
