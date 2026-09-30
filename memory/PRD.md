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

## Phase 5 — Digital society, citizen interaction and social life (implemented 2026-07)
Phases 1–4 were preserved in full: no wallet, ledger, transaction, asset, ownership, listing, order,
identity or world logic was modified, and no data was reset. Phase 5 is an extension layer.

- **Config** (`config.py`): `PROFILE_VISIBILITY_OPTIONS`, `DIGITAL_TITLE_MAX_LENGTH`,
  `PROFILE_BIO_MAX_LENGTH`, `FEATURED_ASSETS_MAX`, `MESSAGE_MAX_LENGTH`, message/connection permission
  options, presence windows, `SOCIAL_RATE_LIMITS`, `BADGE_DEFINITIONS` + thresholds
  (`EARLY_CITIZEN_MAX_CITIZENS`, `WORLD_EXPLORER_MIN_CITIES`, `COLLECTOR_MIN_CATEGORIES`),
  `CITIZEN_SCAN_LIMIT`, `SOCIAL_DISCLAIMER`. New flags: `SOCIAL_ENABLED`,
  `CITIZEN_DIRECTORY_ENABLED`, `MESSAGING_ENABLED`, `NOTIFICATIONS_ENABLED`, `ACTIVITY_ENABLED`,
  `SOCIAL_BADGES_ENABLED`, `PORTFOLIO_RANKING_ENABLED` (off — no wealth leaderboard by default).
- **Models**: `CitizenProfile` (title/bio/featured ids/last_seen), one reusable `Relationship`
  (FOLLOW/CONNECTION/BLOCK with PENDING/ACCEPTED/DECLINED/CANCELLED/REMOVED and an order-independent
  `pair` key), `Conversation`, `Message`, `ConversationReadState`, `Notification`, `ActivityEvent`,
  `Report`, `CitizenBadge`. `UserSettings` was **extended** (not duplicated) with
  `profile_visibility`, `discoverable`, `show_current_city`, `show_online_status`,
  `allow_connection_requests`, `allow_messages_from`, `show_asset_showcase`, `show_badges`,
  `show_visited_locations` (private by default), `show_activity`, `show_connection_counts`.
- **Services**: `social_service` (relationships, blocking, permissions, relationship state),
  `citizen_service` (public read model, privacy resolution, derived lifestyle stats, featured
  holdings, directory/discovery/nearby, presence), `messaging_service`, `notification_service`,
  `activity_service`, `badge_service`, `report_service`. All derived values (portfolio value, asset
  count, cities/countries visited, home) are read from Phase 2/3/4 — never stored again.
- **Privacy**: server-side only. Effective visibility = PRIVATE when Phase 1 `profile_public` is off;
  LIMITED opens to accepted connections; current city obeys Phase 4 `location_visibility`
  (PRIVATE/FRIENDS_ONLY/PUBLIC); visited locations default private; featured holdings are the only
  assets ever exposed and are re-checked against live ownership, so a sold asset (or sold home)
  disappears automatically. Blocks are enforced in every discovery, search, profile and message path
  and are reported generically (`CITIZEN_NOT_FOUND` / `INTERACTION_NOT_ALLOWED`).
- **APIs**: `/api/citizens` (directory/search), `/api/citizens/discover`, `/api/citizens/nearby`,
  `/api/citizens/{alexander_id}` (+ `/assets`, `/badges`, `/activity`), `/api/social/*`
  (me/profile, overview, follow, followers, following, connections + accept/decline/cancel, blocks,
  reports), `/api/conversations*`, `/api/messages`, `/api/notifications*`, `/api/activity`.
  Admin monitoring/moderation: `/api/admin/social/{overview,citizens,relationships,reports}` —
  volumes and report status only, never message content, wallets, ownership or settlement.
- **Integrity**: unique indexes prevent duplicate relationships/connection pairs, duplicate
  notifications (`event_key`) and duplicate messages (`client_reference`); indexes added for
  relationship source/target/status, message conversation/sender/time, notification recipient/read,
  activity actor/time, reports and citizen/city discovery. Migration `backfill_social_settings` only
  adds missing fields (additive, idempotent, no deletions).
- **Audit**: existing `AuditLog` used for `FOLLOW_CREATED/REMOVED`, `CONNECTION_*`,
  `CITIZEN_BLOCKED/UNBLOCKED`, `MESSAGE_SENT/DELETED`, `SOCIAL_PROFILE_UPDATED`,
  `REPORT_CREATED/STATUS_CHANGED`, `BADGE_AWARDED`.
- **Hooks (non-blocking)**: travel/home (Phase 4) publish `TRAVEL_COMPLETED`, `CITY_VISITED`,
  `HOME_ESTABLISHED` activities inheriting location privacy; marketplace publishes `ASSET_ACQUIRED`
  after settlement is final; onboarding creates the citizen profile and syncs badges. Every hook is
  wrapped so the social layer can never affect the economy, ownership or the world.
- **Frontend**: `Citizens` (Discover / Directory / Connections / Requests), public
  `/citizen/:alexanderId` profile (hero, lifestyle stats, featured holdings, badges, activity,
  visited places, private/limited states), `Messages` (conversation list, thread, composer, unread,
  blocked state), `Notifications` (+ shell bell with unread badge), `SocialProfileEditor` on Profile,
  social privacy + blocked citizens in Settings, "Citizens here" on the city page, digital-society
  panels on the dashboard. New components: `CitizenCard`/`CitizenRow`, `RelationshipActions`,
  `BadgeChip`, `PresenceDot`, `NotificationBell`, `ReportDialog`, plus `SocialContext`. The existing
  dark obsidian/gold design system and navigation were extended, never replaced.
- **Not implemented on purpose (later phases)**: likes/reactions/comments, groups, events, jobs,
  businesses, brands, advertising, creator economy, auctions, gifting, real-money payments.

## Verified (static inspection only — user forbade testing, screenshots, installs and deployment)
Python lint clean, ESLint clean, full FastAPI app + all Phase 5 services import successfully and all
128 routes register with correct ordering. No runtime testing was performed. Note: `backend/.env` and
`frontend/.env` are not present in this workspace (gitignored), so the supervisor services are stopped.

## Backlog
P1: admin provisioning command, admin console UI (economy + world + social moderation), email delivery
for password reset, scheduled reconciliation. P2: gifting/private transfers, auctions, richer search,
reputation, groups/communities, event system, world zones and place-level presence.

## Next tasks
Stop at Phase 5. Phase 6 only on explicit instruction.

---

# PHASE 7 — DIGITAL BUSINESS, ENTREPRENEURSHIP & ORGANIZATIONS (this workspace)

## What was built
Citizens can now found and operate fictional digital businesses inside Alexander, completing the loop:
citizen -> create business -> fund treasury -> post work -> hire -> pay -> create products -> sell ->
revenue -> reputation -> level -> growth. Phases 1-6 were extended, never rebuilt or duplicated.

## Architecture decisions (deliberate, non-negotiable)
- **One economy.** A business treasury is a single row in the existing `wallets` collection where
  `user_id` = business id and `account_type` = "BUSINESS". Every movement (capital, distribution,
  expense, work escrow, work payment, payroll, product revenue, closure settlement) calls
  `economy_service` (debit/credit/lock/unlock/reverse) and lands in the existing immutable
  double-entry ledger. No BusinessWallet, no BusinessCurrency, no second ledger.
  Treasuries are created by `business_treasury_service.ensure_treasury()` which NEVER calls
  `allocate_initial` — a business can never receive the citizen 1,000,000 ALEX grant — and are
  unreachable through `/api/wallet/*` (which resolves the wallet from the authenticated user).
- **One Work Market.** `work_listings`/`work_orders` gained additive fields (`employer_type`,
  `employer_business_id`, `employer_business_code`, `employer_display`, `payer_account_id`,
  `salary_period`). `employer_user_id` still means "the citizen who acted", preserving every
  existing query, index and audit trail. Escrow keys stay order-scoped (`work:{order_id}:lock`).
- **One product engine.** `digital_products` gained `owner_type`, `business_id`, `business_name`,
  `seller_display`, `payee_account_id`. Sales settle to the treasury; the authoring citizen keeps
  creator XP/achievements. Products remain metadata + versions and are NEVER executed.
- **One social graph.** Business following reuses `relationships` with `kind = "BUSINESS_FOLLOW"`
  (no index change). Enquiries route to a designated contact citizen through the untouched Phase 5
  `messaging_service`; the `conversations.pair` index was not modified. Reports reuse
  `report_service` with the new `BUSINESS` target type.
- **One world.** Headquarters reference existing countries/cities/districts/buildings only.
- **10% resale rule, assets, ownership and marketplace were not touched at all.**

## New collections (7) — additive
`businesses`, `business_members`, `business_ownership`, `business_events`,
`business_financial_records`, `business_payroll_runs`, `business_achievements`,
plus `business_transfers` for consent-based ownership transfer. Derived statistics live on the
business document (no separate metrics collection). `BusinessFinancialRecord` is accounting context
around an existing economy transaction, never a balance.

## Server-authoritative by design
business_code, identity, treasury balances, capital, revenue, expenses, payroll, ownership units
(integer basis points totalling 10,000), reputation (0-100 derived), XP, level (6 tiers),
achievements, statistics and the "Alexander Estimated Business Value" are all derived or validated
server-side. No endpoint accepts them from a client. Role -> permission matrix
(`FOUNDER/CO_FOUNDER/OWNER/CEO/EXECUTIVE/MANAGER/EMPLOYEE/CONTRACTOR`) is enforced by
`business_service.require_permission()`; membership, role rank and business status are checked on
every mutation. Lifecycle DRAFT -> ACTIVE -> PAUSED/SUSPENDED -> CLOSED with a whitelist of
transitions; suspension is moderation-only; closure preserves all history (never a hard delete),
blocks while escrow is locked, and returns residual treasury to the founder through the economy.

## Privacy
Business profiles are public; citizens are not. Team, applicant and follower listings pass through
Phase 5 `is_discoverable`, profile visibility and block rules plus a per-member `show_publicly`
opt-out; everyone else is counted, never identified. Admins gained monitoring plus suspend/reinstate
only — no ALEX creation/destruction, no balance edits, no ownership moves, no forced payroll, no
reputation edits, no message content.

## Feature flags
`BUSINESS` -> True plus `BUSINESS_ENABLED`, `BUSINESS_CREATION_ENABLED`, `BUSINESS_TREASURY_ENABLED`,
`BUSINESS_HIRING_ENABLED`, `BUSINESS_PAYROLL_ENABLED`, `BUSINESS_PRODUCTS_ENABLED`,
`BUSINESS_SOCIAL_ENABLED`, `BUSINESS_ACHIEVEMENTS_ENABLED`, `BUSINESS_OWNERSHIP_TRANSFER_ENABLED`,
`BUSINESS_DIRECTORY_ENABLED`. `BRANDS`, `AI_WORLD`, `EVENTS` remain False.

## Migration
`backfill_phase7_business_fields()` — additive + idempotent only: sets `account_type: "CITIZEN"` on
existing wallets and `employer_type`/`owner_type`: "CITIZEN" on existing work and product documents
where the field is missing. No reset, no drop, no deletion, no overwrite of Phase 1-6 data.

## Not implemented on purpose
Real brands (reserved names only), securities/shares/dividends/exchange/valuation trading, loans or
banking, business ownership of assets/land/buildings, B2B acquisition market, advertising and
sponsorship, AI-run businesses, automatic payroll schedulers, demo/seed businesses (would require
fabricated citizens), product execution, and anything from Phase 8.

## Verified (static only — user forbade testing, screenshots, installs, deployment)
Python lint clean, ESLint clean apart from three pre-existing shadcn `components/ui` warnings, and
the full FastAPI app imports with 207 routes registered (161 before Phase 7) with static paths
declared before dynamic ones. No runtime testing, no service start, no database write.

## Next tasks
Stop at Phase 7. Phase 8 only on explicit instruction.

---

# PRODUCT PIVOT — Alexanders.life: Meet. Connect. Date. Live. (2026-09)

## Positioning
Alexanders.life is now a **people-first social discovery platform** (dating, friendship, discovery,
experiences) with the original Alexander digital life (world, travel, homes, assets, work, business,
wallet) preserved underneath as the "LIVE" experience layer. Nothing was deleted, reset or rebuilt.

## Backend (additive only)
- `config.py`: flags `PEOPLE_PROFILES_ENABLED`, `DISCOVERY_ENABLED`, `MATCHING_ENABLED`, `DATING_ENABLED`,
  `PROFILE_VIEWS_ENABLED`, `CHAT_REACTIONS_ENABLED`, `SOCIAL_EXPERIENCES_ENABLED` (dedicated — `EVENTS`,
  `BRANDS`, `AI_WORLD` stay False), `VERIFICATION_ENABLED` (False, model only). Catalogs: interests,
  lifestyle, languages, looking-for, dating intents, experience categories, `MINIMUM_AGE = 18`,
  transparent `MATCH_SIGNAL_WEIGHTS`, `VERIFICATION_KINDS`.
- Models: `CitizenProfile` extended in place (birth_date [private], home_city/country [general only],
  languages, interests, looking_for, personality, lifestyle_tags, occupation, education, travel_interests).
  `UserSettings` extended (show_age, show_location, allow_experience_invites_from, record_profile_views,
  show_experiences). `RelationshipKind` + `INTEREST` / `PASS` on the ONE relationship graph (mutual
  INTEREST = MATCHED). New collections: `dating_profiles`, `profile_interactions`, `experiences`,
  `experience_participants`, `experience_invitations`, `verifications`. New notification types
  (PROFILE_VIEWED, PROFILE_LIKED, MATCHED, EXPERIENCE_INVITE/JOINED/ACCEPTED) and report reasons/targets
  (UNWANTED_CONTACT, SUSPICIOUS_BEHAVIOR, UNDERAGE; EXPERIENCE, DATING_PROFILE).
- Services: `profile_service` (people profile, 18+ validation, completeness, verification states,
  anonymous profile views), `matching_service` (transparent pure-function signals + reasons, dating
  hard filters both directions, conversation starters — explicitly not AI), `discovery_service`
  (pool → Phase 5 privacy/block filter → mode → filters → scoring → people cards; sections; social world
  city counts), `dating_service` (opt-in profile, interest/match/pass, anonymous "someone liked you"),
  `experience_service` (create/join/leave/cancel/invite/respond, visibility + invite permissions + blocks,
  admin moderation).
- Reused & extended: `social_service.can_message` (a match opens messaging under CONNECTIONS_ONLY),
  `social_service.block` (also ends INTEREST + pending experience invites), `messaging_service`
  (reactions, mute, muted conversations skip notifications), `report_service` (experience/dating
  targets), `onboarding_service` (`save_people`; completion requires an adult date of birth).
- APIs (`routers/people.py`): `/api/people/{options,me,me/completeness,me/verification,{id},{id}/chat-context}`,
  `/api/discover{,/people,/recommended,/nearby,/world,/home,/pass}`, `/api/dating/profile` (GET/POST/PATCH),
  `/api/matches` (GET/POST/DELETE), `/api/experiences{,/categories,/mine,/invitations,...}`,
  `/api/messages/{id}/reactions`, `/api/conversations/{id}/mute`, `/api/onboarding/people`,
  admin `/api/admin/safety/{overview,experiences}` (never message content). 246 routes register.
- No migration needed: new settings/profile fields default through the models; indexes are additive.

## Frontend
- People-first IA: primary nav Home · Discover · Connections · Messages · Experiences · World · Profile;
  secondary My Life · My Assets · Work · Business · Wallet · Settings; mobile bottom tab bar;
  header no longer shows the ALEX balance.
- New pages: `Discover` (modes DATE/CONNECT/DISCOVER/LIVE, full filters, 5 sections), `PersonProfile`
  (/person/:id and /citizen/:id; old profile kept at /citizen/:id/life), `MyProfile` (/profile — about,
  intent, interests, lifestyle, work, dating profile; old page kept at /profile/identity), `Connections`
  (connections/requests/matches), `Experiences` + `ExperienceDetail`, 7-step people-first `Onboarding`
  (lands in /discover), people-first `Dashboard` (/api/discover/home).
- Components: `components/people/PeopleUI.jsx` (PersonCard, ModeTiles, ChipPicker, CompletenessCard…),
  `ExperienceUI.jsx` (ExperienceCard, Create/Invite dialogs), `SocialWorld.jsx` (World page header).
- Messages: shared-interest banner, conversation starters, reactions, delete, mute, invite to experience,
  report. Settings: new privacy controls. Register: 18+ confirmation.
- Marketing: new Home (MEET YOUR PEOPLE. FIND YOUR WORLD.), `/discover`, `/dating`, `/friendship`,
  `/experiences` public pages (logged-in users get the app), repositioned nav/footer/FAQ/How-it-works/
  About/World/Life copy, SEO title "Alexanders.life — Meet. Connect. Date. Live." Old /properties,
  /business, /economy kept as supporting pages.

## Verified (static only — user forbade tests, screenshots, installs, deployment)
Python lint clean; ESLint clean; FastAPI app imports with 246 routes; frontend dev server compiles.
No runtime/API/UI testing performed.

## Backlog
Admin console UI for safety overview, real verification provider, AI recommendation engine plugged into
`matching_service.SIGNALS`, experience chat threads, photo galleries (multiple photos), "who liked me"
premium-free reveal rules, scheduled completion of past experiences.

## Refinement pass (2026-09) — safety, gallery, group chat, date ideas
- Safety Dashboard: `services/safety_service.py` (overview, filtered reports, report detail with
  reported-user summary + target context, status change, internal notes `reports.internal_notes`,
  moderation actions WARN / SUSPEND_USER / RESTORE_USER / HIDE_DATING_PROFILE / REMOVE_EXPERIENCE /
  NO_ACTION, append-only `moderation_actions` log). Message reports show metadata only — never content.
  Routes `/api/admin/safety/{dashboard,reports,reports/{id},reports/{id}/status,notes,actions}`.
  UI `/admin/safety` (`pages/AdminSafety.jsx`, admin-only, linked in account menu for ADMIN role).
- Photo gallery: `CitizenProfile.photos` (additive) + `profile_service` gallery functions; primary photo
  = existing avatar (avatar URLs unchanged). Uploads reuse `/api/avatar/upload`; `storage_service.is_configured()`
  gates uploads (503 STORAGE_UNAVAILABLE instead of a crash). Object storage needs EMERGENT_LLM_KEY,
  which is NOT configured → uploads are disabled until storage is connected; UI shows a notice.
  Routes `/api/people/me/photos` (GET/POST), `/order` (PUT), `/{id}/primary` (POST), `/{id}` (DELETE).
  UI `components/people/PhotoGallery.jsx` (MyProfile), gallery viewer on PersonProfile.
- Experience group chat: reuses `conversations` (kind=EXPERIENCE, pair=EXPERIENCE:<id>, empty
  participant_user_ids so DM lists are untouched) + `messages` + read states/mute + notifications
  (EXPERIENCE_MESSAGE, EXPERIENCE_UPDATE on cancel). Membership = JOINED participants; blocks hide
  messages both ways. Routes `/api/experiences/{id}/chat` (GET/POST), `/chat/{message_id}` (DELETE),
  `/chat/mute` (POST). Reactions work on group messages. UI `components/people/GroupChat.jsx`.
- First Date Ideas: `config.DATE_IDEAS` + `experience_service.date_ideas` (shared visible interests,
  shared activities, shared/own city, suggested world place; explicitly not a compatibility claim).
  Route `/api/people/{id}/date-ideas`. UI `DateIdeas` (PersonProfile + invite dialog) → prefilled
  CreateExperienceDialog.
- Journey rail on PersonProfile (Discover → Profile → Connect → Chat → Common interest → Ideas →
  Invite → Experience → Relationship) from `journey` in `/api/people/{id}`.
- City social: `/api/discover/city/{id}` + `components/people/CitySocial.jsx` at top of CityPage
  (people, popular activities, experiences, places, businesses).
- Discover: mode descriptions, CONNECT one-tap intents (Friendship / Networking / Activities / Meeting
  people via `?mode=CONNECT&for=`). Dating opt-in tightened: enabling needs DOB 18+, intent AND
  interested_in; dating discovery requires both sides configured.
- Public copy: remaining empire/billionaire lines repositioned (footer, Life, Economy, Business,
  Properties); `/welcome` legacy landing now redirects to `/`.
- Static checks only (lint + app import, 263 routes, webpack compiled). No tests run by request.

## Visual refinement (2026-06) — semantic social accents
- Tokens: `date` (rose #E8A0AD/#C96F80), `connect` (blue #8FB8D8/#477A9E), `discover` (sky #9CCFE3) as CSS vars in index.css + Tailwind colors (with pale tints). Gold stays brand/Live/World.
- `ACCENT` map in constants/people.js drives MODES tiles, Home "Four ways" cards, FeaturePage eyebrow/cards.
- `NAV_ACCENT` in constants/navigation.js: Discover (sky) + Connections (blue) active/hover in header, side nav, mobile nav/tabs.
- Dating UI (interest button, match pill, dating gate/CTA, matches card, profile dating, Matched badge, hero heart) moved from Tailwind rose to `date` tokens. Error/safety reds unchanged.
- Not tested (user forbade tests/screenshots/builds).

## Environment enabled (2026-06)
- backend/.env: MONGO_URL (local), DB_NAME=test_database, CORS_ORIGINS, JWT_SECRET (randomly generated), EMERGENT_LLM_KEY (platform key, for Object Storage). frontend/.env: REACT_APP_BACKEND_URL (workspace preview URL), WDS_SOCKET_PORT. Both gitignored.
- Backend boots; "Object storage initialized" logged; storage_available=true. Upload flow itself not yet exercised end-to-end.
- Homepage imagery swap to AI portraits: deferred by user.

## Homepage sample portraits (2026-06)
- 4 fictional AI portraits (R_28 m, A_26 f, M_31 m, K_24 f) in frontend/public/images/samples/, wired via SAMPLE_IMAGES in constants/people.js (SAMPLE_PEOPLE only). Hero photos unchanged.

# SOCIAL DISCOVERY UPGRADE (2026-09) — deeper, more discoverable, mobile-first
Workspace = real repo (origin gopaldgiri-collab/Alexanders_PCT, HEAD 8bf85db == origin/main at start).
Env recreated (gitignored .env files were missing): backend MONGO_URL/DB_NAME/CORS/JWT_SECRET(new random)/EMERGENT_LLM_KEY/FRONTEND_URL; frontend REACT_APP_BACKEND_URL/WDS_SOCKET_PORT.

## Backend (additive only)
- config: category INTEREST_CATALOG (Books/Movies/Music/Sports/Travel/Food/Lifestyle, all legacy items kept), INTEREST_CATEGORY_OF,
  PEOPLE_INTERESTS_MAX=25, LOOKING_FOR + TRAVEL/SPORTS/STUDY/CREATIVE/GAMING/EVENTS, EXPERIENCE_CATEGORIES + SPORTS/FITNESS/OUTDOOR/LEARNING/SOCIAL,
  EXPERIENCE_DISCOVERY_GROUPS (12), QUICK_QUESTIONS(+choices), PROFILE_PROMPTS, DAILY_QUESTIONS, WEEKLY_THEMES,
  LOCATION_DIRECTORY (country→region→city centres), DISTANCE_KM_OPTIONS, PUBLIC_CITY_HUBS (pune/mumbai/dubai/london).
- models: CitizenProfile + quick_answers, prompts, home_region, nationality, places_lived/visited, want_to_visit; DailyAnswer (+ daily_answers indexes).
- services: location_service (city-centre resolve, haversine, coarse distance_band), daily_service (question/answer/distribution counts, daily set),
  matching (in_common, explained_starters, richer templates — rules-based, not AI), discovery (country/region/city/destination filters,
  NEARBY/WITHIN_25/50/100, 9 new "people like you" sections, card distance_band + prompt), experience browse group + for_you.
- Demo hard guards: social_service.is_demo_user → no connection/message/invite/interest (plus existing NOBODY settings); demo profiles enriched additively.
- routes: /api/discover/{daily,daily/question,daily/answer,locations}; /discover/people new params; /discover/home.daily; /people/{id} starters_explained,
  daily_answer, distance_band; chat-context in_common/starters_explained; /experiences?group=; public router /api/public/{cities,city/{slug},
  interest/{slug},experience/{id},daily-question,share/{experience|city|interest}/{id}} (aggregates only, counts bucketed <10, OG HTML share pages).

## Frontend
- ProfileDepth.jsx: TagPicker (search + category tabs), TagInput, QuickAnswersEditor, PromptsEditor, PromptCards, QuickAnswerList, InCommon, DailyQuestionCard, Rail.
- Discover: bottom-sheet (mobile)/side panel (desktop) filters, mode-specific location presets, quick location chips, 10 partner intents, swipe rails.
- Home: daily people rail, today's question, experience, weekly theme, conversation starter, place; desktop right rail; compact mobile mode tiles.
- MyProfile: prompts, get-to-know-me, places, region/nationality with directory datalists. PersonProfile: in-common, prompts, answers, places, distance.
- Messages: explained starters. Experiences: 12 group chips (?group=), For you, share button. Onboarding: TagPicker.
- Public: /meet-people /make-friends /travel-friends /activity-partners /social-discovery /people/:city /dating/:city /interests/:slug /e/:id,
  homepage sections, FAQ (15 Q + JSON-LD), footer internal links, robots.txt, sitemap.xml, manifest.json, app meta tags, useSeo robots.

## Tested
Smoke (iteration_2): 18/18 backend + mobile/desktop UI flows pass. Test user: tester@alexanders.life / Tester!2345.

## Backlog
Neighbourhood-level discovery (privacy review first), referral links, pre-rendering/SSR for SEO pages, admin UI for demo toggle,
weekly theme experiences, notification digest for new people in your city (opt-in).

# SEO + GROWTH PASS (2026-09)
- Build-time pre-render: frontend/scripts/prerender.js (run by `yarn build` = `craco build && node scripts/prerender.js`; never fails the build).
  Server-renders the real marketing components (babel hook + StaticRouter) for 36 public routes → build/<route>.html + build/<route>/index.html
  with unique title/description/canonical/OG/Twitter/JSON-LD; build/index.html = homepage + path-aware canonical + fallback guard;
  generates sitemap.xml + robots.txt from REACT_APP_SITE_URL (default https://alexanders.life). Pristine shell kept as build/_spa-shell.html.
- lib/seo.js: SITE_URL canonical, pure buildHead(), SSR collector (globalThis.__ALEX_SEO__), auto BreadcrumbList.
- SectionIntro `level` prop → every public page has one <h1>. RelatedLinks/RELATED map for internal linking.
- Invites: invites + invite_events collections; GET /api/invites/me, POST /api/invites/claim, GET /api/invites/admin/summary;
  public GET /api/public/invites/{code}, POST .../open, .../signup-started; ONBOARDED recorded in onboarding complete. No rewards.
  Frontend: /join/:code (noindex, mobile-first), /invite page, Home invite card, nav entry, claim after register/Google.
- Profile share: GET /api/public/profile/{aid}, /api/public/share/profile/{aid} (PUBLIC + discoverable only, noindex).
- Fixes: photo is_primary (avatar has image_url, not media_path); Messages.jsx exhaustive-deps warning (blocked strict CI build).
- Daily questions +6 light ones; interests split into 13 categories (116 unique, legacy kept).
- Deployment caveat (Emergent support KB): Cloudflare SPA routing may serve root index.html for all routes; verify after deploy with
  `curl -s https://alexanders.life/faq | grep -o '<title>[^<]*'`.

# LAUNCH READINESS PASS (2026-09)
- Invite funnel: SHARED (POST /api/invites/shared) → OPENED → SIGNUP_STARTED → SIGNUP_COMPLETED → ONBOARDED → FIRST_DISCOVERY (hooked in GET /api/discover and /api/discover/people).
- GET /api/invites/welcome + POST /welcome/dismiss → Home InviteWelcome card ("Your first connection could be waiting for you." / View <inviter>), no auto-connect.
- GET /api/invites/admin/insights?days=7|30|90 (admin) → /admin/invites page (CSS bar chart, aggregate only); AppShell admin menu link.
- Public experience view adds host public identity (public profiles only). ShareButtons (native/WhatsApp/copy) on experience detail, /e/:id, city hubs.
- Join page: "You've been invited to Alexanders.life" + "<inviter> invited you to join Alexanders.life." (public inviter only).
- Deploy BLOCKED: first deploy needs 50 ECUs/month, balance 20. alexanders.life currently = Hostinger parked page (domain not linked).
- Preview tester (tester@alexanders.life) promoted to ADMIN in preview DB for testing.

## 2026-06 Header cleanup
- Public header is now a single row: Discover, Dating, Friendship and Experiences are always visible. World, Life and How It Works sit under an animated "Explore" dropdown (NavDropdown.jsx).
- Auth: one "Join Alexanders" dropdown with Sign up and Sign in. Logged-in users see a single "Open Alexanders" button. The mobile drawer has one Sign up and one Sign in button.
