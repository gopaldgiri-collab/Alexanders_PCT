# Alexander — PRD (living document)

## Original problem statement
Build **Phase 1 of Alexander**, a large-scale digital-life game/platform. Phase 1 establishes only the
foundation: application shell, authentication, account model, anonymous Alexander public identity with a
unique auto-generated ID (`Alexander_[LETTER]_[NUMBER]`), avatar/profile foundation, onboarding,
server-authoritative wallet with a one-time **1,000,000 ALEX** allocation, dashboard, settings, role/permission
foundation, audit foundation, extensible DB/API structure and a reusable dark premium design system.
Explicitly out of scope: economy, marketplace, jobs, businesses, social, brands, ads, AI citizens, global world,
real-money purchases, deployment, installers.

## User decisions (locked)
- Auth: **both** JWT email+password **and** Google (Emergent-managed) on one internal user model, with linking.
- Password reset: **dev mode** — secure short-lived token returned by the API, no email provider.
- Avatar: **presets + user upload** (validated type/size, object storage).
- Visual direction: **dark, premium, futuristic** — obsidian base, champagne-gold accents, Cinzel/Plus Jakarta
  Sans/JetBrains Mono, subtle borders, restrained motion.
- Admin: **no seeded admin**, no hard-coded credentials — role/permission foundation only.
- Process constraint from user: no builds, no installs, no automated test phase, no screenshots, no deployment.

## Architecture
Backend (FastAPI, modular, all routes under `/api`):
- `backend/server.py` — app factory, CORS, consistent error handlers, startup indexes + storage init
- `app/config.py` — game configuration: `INITIAL_ALEX_BALANCE`, identity format, feature flags, upload limits
- `app/db.py` — Mongo client + all unique indexes/constraints
- `app/models.py` — `BaseDocument` (`_id` ⇄ `id`, UUID internal identity, ISO-UTC timestamps) and entities:
  `User`, `AlexanderIdentity`, `Avatar`, `Wallet`, `Onboarding`, `AlexAllocation`, `AuditLog`, `UserSettings`
- `app/security.py` — bcrypt hashing, JWT access/refresh, httpOnly cookies, rate limiting
- `app/deps.py` — `get_current_user` / `get_active_user` / `get_onboarded_user` / `get_admin_user`
  (authentication → identity → authorization → account status; user identity never taken from the client)
- `app/services/` — `audit`, `identity`, `wallet`, `avatar`, `onboarding`, `user`, `storage`
- `app/routers/` — `auth`, `onboarding`, `profile` (+settings/wallet), `avatar` (+media), `admin`, `platform`

Frontend (React, `src/`):
- `context/AuthContext.js` — three-state session, refresh-on-401, Google callback awareness
- `components/alexander/` design system — `AppShell`, `AuthLayout`, `Logo`, `Panel`/`PanelHeading`/`FieldRow`,
  `AlexBalance`, `AvatarOrb`, `StatusBadge`, `ComingSoonCard`, `States` (loading/error/empty), `FormError`
- `pages/` — Landing, Login, Register, ForgotPassword, ResetPassword, AuthCallback, Onboarding, Dashboard,
  Profile, Wallet, Settings, ComingSoon, NotFound
- `constants/navigation.js` — module registry so later phases plug in without redesign

## Implemented (2026-06)
- Register / login / logout / refresh / me with bcrypt + JWT httpOnly cookies, brute-force lockout, rate limits
- Google sign-in exchange endpoint that links to an existing account by email instead of duplicating it
- Dev-mode password reset (hashed, single-use, TTL token) and password change with session rotation
- Immutable UUID internal user ID; email never used as the primary identity or shown publicly
- Server-side unique Alexander ID generation with DB uniqueness constraint and retry; no rename path
- Onboarding: start → profile → avatar → complete, status stored server-side, fully idempotent completion
- Wallet foundation: exactly one wallet per user, exact integer-string balance, read-only API, no mutation endpoint
- One-time `INITIAL_PLAYER_ALLOCATION` of 1,000,000 ALEX, traceable record, duplicate-proof by unique index
- Avatar: 4 presets + validated upload (magic-byte sniffing, 2 MB cap) to Emergent object storage, served via backend
- Public profile endpoint exposing only intended public fields, gated by privacy settings
- Settings: account view, password change, privacy foundation, logout
- Role foundation (PLAYER/ADMIN), account statuses (ACTIVE/SUSPENDED/DISABLED) enforced on every protected route
- Admin foundation: user list/detail, status change (with session invalidation), audit log read — no economy controls
- Audit records for account creation, login/logout, identity, wallet, allocation, profile, avatar, password, status
- Feature flags with only Phase 1 capabilities enabled
- Dark premium design system, responsive shell, accessible labels/focus rings, data-testid coverage

## Verified
Backend flow confirmed manually before the no-testing instruction: register → onboarding start/profile/avatar →
complete (twice) → wallet reads exactly `1,000,000` once; wallet blocked pre-onboarding; admin route forbidden for
players; public profile returns only public fields; dev reset token issued. Frontend login → dashboard rendered.
Not verified: Google OAuth round-trip (needs a real Google account), avatar upload through the UI.

## Implemented — Phase 2 (2026-06): ALEX economy & ledger
Extended Phase 1 in place; no system was rebuilt or duplicated.
- `app/services/economy_service.py` — the single authoritative balance engine: amount parsing (exact integers,
  no floats), optimistic compare-and-swap balance mutation, `credit` / `debit` / `transfer` / `lock` / `unlock` /
  `reverse` / `allocate_initial`. Only `transfer` is reachable by a player; there is no client-facing credit API.
- `app/services/ledger_service.py` — double-entry read side: cursor-paginated history with
  ALL/RECEIVED/SENT/SYSTEM/PENDING/FAILED filters, owner-scoped transaction detail, wallet-vs-ledger reconciliation.
- Models — `Wallet` gained `available` / `locked` / derived `total` and `WalletStatus` (ACTIVE/FROZEN/CLOSED);
  new `Transaction` (idempotency key, type, status, sender/receiver wallet + user + Alexander ID, reference
  type/id, description, metadata, timestamps, `reverses_transaction_id`) and append-only `LedgerEntry`.
- Integrity: unique indexes on `transactions.idempotency_key`, `(user_id, currency)` wallets,
  `(transaction_id, wallet_id, direction)` ledger entries, one initial allocation per user; available balance can
  never go negative; completed transactions are never mutated or deleted; a failed transfer leg is compensated
  with an automatic REVERSAL so no partial transfer can survive.
- `app/migrations.py` — safe, idempotent upgrade: Phase 1 wallets gain `available`/`locked` with the existing
  balance preserved, and Phase 1 initial allocations are backfilled into the ledger without touching balances.
- `app/routers/wallet.py` — `GET /api/wallet`, `/wallet/limits`, `/wallet/recipient/{alexander_id}`,
  `POST /wallet/transfer` (rate limited, idempotency key), `GET /wallet/transactions`,
  `GET /wallet/transactions/{id}` (own only). The Phase 1 wallet endpoint moved here.
- Admin monitoring only — `/api/admin/economy/overview|transactions|wallets|reconciliation`.
  No add / remove / set / edit balance endpoint or button exists anywhere.
- Config centralized in `app/config.py`: `CURRENCY_CODE`, `CURRENCY_DECIMALS`, `INITIAL_ALEX_BALANCE`,
  `MIN_TRANSFER_ALEX`, `MAX_TRANSFER_ALEX`, `DAILY_TRANSFER_LIMIT_ALEX`, and a documentation-only
  `USD_TO_ALEX_RATE` ($1 = 1,000,000 ALEX). No payment provider anywhere.
- Frontend — wallet page rebuilt in the existing visual language: available/locked/total, transfer dialog with
  review → confirm → receipt (transaction ID), filtered paginated history, transaction detail dialog,
  BigInt compact formatting (1.2B / 1.5T) alongside exact values. Dashboard/header show the authoritative total.
- Bug found and fixed while migrating: `sparse` unique indexes also index explicit `null`, which blocked a second
  password-only user and the ledger backfill. Replaced with partial unique indexes (`$type: "string"`).

## Verified (inspection only — no test suite run, per instruction)
Backend imports and starts cleanly; migration ran and is idempotent; both existing accounts (one password, one
real Google account) kept exactly 1,000,000 ALEX; reconciliation reports `balanced: true` across all wallets.
Not exercised: the transfer/lock/reverse endpoints at runtime, and the upgraded wallet UI.

## Implemented — Phase 3 (2026-06): Universal Assets, Ownership & Marketplace
Extended Phases 1–2 in place. No auth, identity, wallet, economy or ledger code was replaced, and no
second money system exists — all ALEX movement still goes through the Phase 2 economy service.
- **Universal Asset Engine** (`app/services/asset_service.py`): one generic `Asset` model with
  category + type separation driven by the `ASSET_CATEGORIES` registry in config (PROPERTY, LAND, BUILDING,
  VEHICLE, LANDMARK, DIGITAL_OBJECT, EXPERIENCE open; BUSINESS/COMPANY/BRAND/CREATOR_PRODUCT/COUNTRY/
  TERRITORY/EVENT/SERVICE reserved and closed). Human-readable codes (`AST-PROP-000001`) from an atomic
  counter alongside the internal UUID; status, visibility, structured location, extensible metadata and media.
- **The 10% resale rule** lives in exactly one function: `minimum_resale_price = ceil(previous completed
  acquisition price × 11 / 10)`, always derived from the last completed sale — never from base value, current
  valuation or any client-supplied number. Recalculated server-side on listing creation, price change and purchase.
- **Ownership** (`ownership_service.py`): one record per ownership period with transfer number, acquisition
  price, acquisition transaction and order; the full set is the preserved provenance history. There is no
  client-callable `changeOwner`.
- **Marketplace** (`marketplace_service.py`): `Listing` (unique ACTIVE listing per asset enforced by a partial
  index) and `Order` (unique idempotency key). Purchase re-reads listing + asset, re-verifies seller ownership,
  price, buyer wallet and self-purchase, then claims listing and asset with conditional updates so only one of
  two concurrent buyers can win; settlement runs through `economy_service.settle_order` (MARKETPLACE_PURCHASE +
  MARKETPLACE_SALE, both referencing `MARKETPLACE_ORDER`/order id), and any later failure reverses settlement
  rather than leaving a partial sale. Seller cancellation and price updates are blocked while a purchase holds a lock.
- **World catalogue** (`app/world_seed.py`): 8 locations and 14 primary-market assets (Alexander as seller),
  spanning 150,000 ALEX collectibles to a 2.4B ALEX landmark, seeded idempotently by `seed_key`.
- **APIs**: `/api/assets` (discovery, categories, mine, portfolio, detail, history),
  `/api/marketplace/listings` (+ mine, price, cancel), `/api/marketplace/orders` (+ detail), all rate limited
  and authorization-derived from the session. Admin gains monitoring only:
  `/api/admin/marketplace/overview|listings|orders` and `/api/admin/assets` — no ownership or balance editing.
- **Frontend**: Market discovery with category/sort/price filters and pagination, asset detail with gallery,
  record, metadata, provenance and disclaimer, purchase confirmation (asset, price, balance, remaining) with a
  receipt showing transaction and ownership IDs, list-for-sale dialog showing the enforced minimum, remove
  listing, My Assets with portfolio summary, and a dashboard holdings panel. Market/Assets are now live nav items.

## Verified (inspection only — no test suite run, per instruction)
Backend imports and starts cleanly; world seed ran once and is idempotent across restarts; frontend compiles
successfully. Phase 1/2 data untouched. Not exercised at runtime: purchase, listing, cancellation and the new UI.

## Implemented — Phase 4 (2026-06): Digital World, Citizen Life & Global Locations
Additive only. No Phase 1–3 system was rebuilt, no data was reset, and balances/assets/ownership/
marketplace records are untouched. The world references Phase 3 assets — it never duplicates them.
- **World hierarchy** (`countries`, `regions`, `cities`, `districts`, `places`, `buildings`): a shared
  `WorldEntity` shape with UUID + stable human codes (`COUNTRY-AE`, `CITY-DXB`, `DISTRICT-DOWNTOWN-DXB`,
  `BLDG-DXB-LUXTOWER`), statuses (ACTIVE/COMING_SOON/SUSPENDED/ARCHIVED), media, geo metadata and timezones.
  Archival by status only — no destructive deletes.
- **World reads** (`world_service.py`): countries, cities by country, city/district/place/building details,
  featured `explore`, and public search across geography, public assets and Alexander IDs. All queries are
  filtered and limited; the hierarchy is never returned in one payload.
- **Asset ↔ world mapping** (`world_geography_seed.py`): all 14 Phase 3 assets received
  `location.country_id/city_id/district_id/building_id/place_id` with **zero change** to price, ownership,
  valuation or listings. Seed is idempotent (11 countries, 19 cities, 11 districts, 10 places, 6 buildings).
- **Citizen life** (`citizen_world_service.py`): server-authoritative `citizen_world` state — current
  country/city/district/place/building, presence, location visibility (PRIVATE by default), digital home.
  New citizens are placed in the configurable `DEFAULT_STARTING_CITY_CODE` during onboarding.
- **Digital home**: only an owned, active, residential property in an active location may be set; removal
  clears the designation only (never sells, transfers or revalues), and selling a home automatically clears
  the designation via a hook in the marketplace purchase flow.
- **Travel**: `Travel` records with PLANNED/IN_TRANSIT/ARRIVED/CANCELLED; arrival and the location update
  happen together, visits are upserted with counts, and travel costs no ALEX. Travel never touches wallets,
  ownership, asset locations or listings. Clients cannot set `current_city_id` directly.
- **APIs**: `/api/world/{explore,countries,cities,districts,places,buildings,search}`, `/api/location/me`,
  `/api/location/visibility`, `/api/location/citizen/{alexander_id}` (visibility-gated), `/api/home`
  (GET/PUT/DELETE), `/api/travel` (POST/GET/GET by id). Admin monitoring only:
  `/api/admin/world/{overview,cities,travel}` — no geography, ownership or balance mutation.
- **Frontend**: World explore page (your world strip, countries, featured cities, notable assets), country
  page, city page (districts/places/buildings, category-filtered assets, local time, travel button,
  "you are here"), one reusable district/place/building page with breadcrumbs, My World / My Home page
  (home assign & remove, recent travel, places visited, location privacy), world-aware dashboard strip,
  and My Assets grouped by city. Existing design system and nav were extended, not replaced.
- Feature flags added to the existing flag set: `WORLD_ENABLED`, `WORLD_DIRECTORY_ENABLED`,
  `TRAVEL_ENABLED`, `LOCATION_PRESENCE_ENABLED`. World events are recorded through the existing audit system
  (`HOME_ASSIGNED`, `HOME_REMOVED`, `TRAVEL_STARTED`, `TRAVEL_COMPLETED`, `LOCATION_CHANGED`).

## Verified (inspection only — no test suite run, per instruction)
Backend starts clean; geography seed idempotent; all 14 assets placed with economics unchanged; both wallets
still hold exactly 1,000,000 ALEX; frontend compiles. Not exercised at runtime: travel, home assignment and
the new world screens.

## Backlog
P1: admin provisioning command, admin console UI (economy + world), email delivery for password reset,
scheduled reconciliation. P2: gifting/private transfers, auctions, richer search, reputation, achievements,
world zones and place-level presence.

## Next tasks
Stop at Phase 4. Phase 5 only on explicit instruction.
