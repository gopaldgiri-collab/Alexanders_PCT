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

## Backlog
P0: none blocking. P1: admin provisioning command, email delivery for password reset, admin economy UI screen,
scheduled reconciliation job. P2: reputation, achievements, module scaffolds.

## Next tasks
Stop at Phase 2. Phase 3 (marketplace/assets) only on explicit instruction.
