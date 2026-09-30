#====================================================================================================
# START - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

# THIS SECTION CONTAINS CRITICAL TESTING INSTRUCTIONS FOR BOTH AGENTS
# BOTH MAIN_AGENT AND TESTING_AGENT MUST PRESERVE THIS ENTIRE BLOCK

# Communication Protocol:
# If the `testing_agent` is available, main agent should delegate all testing tasks to it.
#
# You have access to a file called `test_result.md`. This file contains the complete testing state
# and history, and is the primary means of communication between main and the testing agent.
#
# Main and testing agents must follow this exact format to maintain testing data. 
# The testing data must be entered in yaml format Below is the data structure:
# 
## user_problem_statement: {problem_statement}
## backend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.py"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## frontend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.js"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 0
##   run_ui: false
##
## test_plan:
##   current_focus:
##     - "Task name 1"
##     - "Task name 2"
##   stuck_tasks:
##     - "Task name with persistent issues"
##   test_all: false
##   test_priority: "high_first"  # or "sequential" or "stuck_first"
##
## agent_communication:
##     -agent: "main"  # or "testing" or "user"
##     -message: "Communication message between agents"

# Protocol Guidelines for Main agent
#
# 1. Update Test Result File Before Testing:
#    - Main agent must always update the `test_result.md` file before calling the testing agent
#    - Add implementation details to the status_history
#    - Set `needs_retesting` to true for tasks that need testing
#    - Update the `test_plan` section to guide testing priorities
#    - Add a message to `agent_communication` explaining what you've done
#
# 2. Incorporate User Feedback:
#    - When a user provides feedback that something is or isn't working, add this information to the relevant task's status_history
#    - Update the working status based on user feedback
#    - If a user reports an issue with a task that was marked as working, increment the stuck_count
#    - Whenever user reports issue in the app, if we have testing agent and task_result.md file so find the appropriate task for that and append in status_history of that task to contain the user concern and problem as well 
#
# 3. Track Stuck Tasks:
#    - Monitor which tasks have high stuck_count values or where you are fixing same issue again and again, analyze that when you read task_result.md
#    - For persistent issues, use websearch tool to find solutions
#    - Pay special attention to tasks in the stuck_tasks list
#    - When you fix an issue with a stuck task, don't reset the stuck_count until the testing agent confirms it's working
#
# 4. Provide Context to Testing Agent:
#    - When calling the testing agent, provide clear instructions about:
#      - Which tasks need testing (reference the test_plan)
#      - Any authentication details or configuration needed
#      - Specific test scenarios to focus on
#      - Any known issues or edge cases to verify
#
# 5. Call the testing agent with specific instructions referring to test_result.md
#
# IMPORTANT: Main agent must ALWAYS update test_result.md BEFORE calling the testing agent, as it relies on this file to understand what to test next.

#====================================================================================================
# END - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================



#====================================================================================================
# Testing Data - Main Agent and testing sub agent both should log testing data below this section
#====================================================================================================

user_problem_statement: |
  ALEXANDER — PHASE 5: Digital Society + Citizen Interaction + Social Life.
  Phases 1-4 (identity, ALEX economy/ledger, assets/marketplace, world/travel/home) are complete and
  must be preserved. Phase 5 adds public citizen profiles, citizen directory + Alexander ID search,
  follow/unfollow, connection requests, blocking, reporting, nearby citizens, city population,
  digital presence, private messaging, notifications, an activity foundation, asset showcase,
  badge foundation, lifestyle statistics, privacy controls, moderation + admin social monitoring,
  audit integration, rate limiting, indexes and responsive premium UI.
  Execution restrictions from user: NO TESTING, NO SCREENSHOTS, NO INSTALL, NO DEPLOY, NO PRODUCTION,
  NO PHASE 6. Implementation only.

backend:
  - task: "Phase 5 social relationship engine (follow / connection / block)"
    implemented: true
    working: "NA"
    file: "backend/app/services/social_service.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "One reusable Relationship model (FOLLOW/CONNECTION/BLOCK) with unique indexes on (kind, actor, target) and a unique connection pair key. Self-interaction blocked, generic block restrictions, connection permission modes, audit + notification integration, configurable rate limits. NOT TESTED per user instruction (NO TESTING)."
  - task: "Public citizen read model, directory, discovery, nearby, presence"
    implemented: true
    working: "NA"
    file: "backend/app/services/citizen_service.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "Server-side privacy resolution (PUBLIC/LIMITED/PRIVATE), derived lifestyle stats from Phase 2/3/4, featured holdings filtered against live ownership, nearby citizens driven by Phase 4 location privacy, bounded directory scan + pagination. NOT TESTED per user instruction."
  - task: "Private messaging (conversations, messages, unread, read state)"
    implemented: true
    working: "NA"
    file: "backend/app/services/messaging_service.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "Participant-only access (no IDOR signal), sender derived from session, configurable max length, client_reference idempotency index, soft deletion, block/permission enforcement, content excluded from audit logs. NOT TESTED per user instruction."
  - task: "Notifications, activity foundation, badges, reports + admin moderation"
    implemented: true
    working: "NA"
    file: "backend/app/services/notification_service.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "Notification dedupe via unique event_key, mark-all-read, chronological privacy-filtered activity feed, server-derived badges, report workflow with admin status updates (no wallet/ownership/marketplace side-effects, no message content exposed to admins). NOT TESTED per user instruction."
  - task: "Phase 5 API surface, indexes, migration and Phase 1-4 hooks"
    implemented: true
    working: "NA"
    file: "backend/app/routers/social.py"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "/api/citizens, /api/social/*, /api/conversations, /api/messages, /api/notifications, /api/activity plus /api/admin/social/*. Idempotent settings backfill (no data reset), new indexes, non-blocking social hooks in travel/home/marketplace/onboarding. Import check only — NOT TESTED per user instruction."

frontend:
  - task: "Citizens directory + discovery, public citizen profile, messages, notifications UI"
    implemented: true
    working: "NA"
    file: "frontend/src/pages/Citizens.jsx"
    stuck_count: 0
    priority: "high"
    needs_retesting: false
    status_history:
        -working: "NA"
        -agent: "main"
        -comment: "New pages Citizens, CitizenProfilePage (/citizen/:alexanderId), Messages, NotificationsPage; components CitizenCard, RelationshipActions, BadgeChip, PresenceDot, NotificationBell, ReportDialog, SocialProfileEditor; SocialContext for shell badges; Settings social privacy; CityPage 'Citizens here'; Dashboard society panels. Loading/empty/error/private/blocked states included. NOT TESTED and NO SCREENSHOTS per user instruction."

metadata:
  created_by: "main_agent"
  version: "1.0"
  test_sequence: 0
  run_ui: false

test_plan:
  current_focus: []
  stuck_tasks: []
  test_all: false
  test_priority: "high_first"

agent_communication:
    -agent: "main"
    -message: |
      Phase 5 implemented as an extension of the existing architecture. Phases 1-4 code paths, models,
      services and data were preserved: no wallet/ledger/asset/marketplace/world logic was modified,
      and the only migration added is an additive, idempotent backfill of new privacy fields.
      IMPORTANT: The user explicitly forbade testing, screenshots, installs and deployment for this
      task, so NO automated tests were run and the testing agent was intentionally NOT invoked.
      Note for the environment: backend/.env and frontend/.env are absent in this workspace (they are
      gitignored), so the supervisor backend/frontend services are stopped. Verification was limited
      to static analysis: Python lint, ESLint and a module/route import check.

## Phase 7 — Digital Business (implementation complete, NOT tested by request)
The user explicitly forbade testing, screenshots, installs and deployment for this task, so neither
`deep_testing_backend_v2` nor any frontend testing agent was invoked and no service was started.
Static verification only: Python lint clean, ESLint clean (except 3 pre-existing `components/ui`
warnings), full app imports with 207 routes.

Backend added: `app/services/business_service.py`, `business_hr_service.py`,
`business_treasury_service.py`, `app/routers/business.py` (+40 routes), admin business monitoring,
`/api/world/cities/{id}/businesses`, business block on `/api/command-center`, Phase 7 models,
indexes, errors and one additive idempotent migration.
Frontend added: `pages/Business.jsx`, `BusinessCreate.jsx`, `BusinessProfile.jsx`,
`BusinessDashboard.jsx`, `MyBusinesses.jsx`, `components/alexander/BusinessCards.jsx`, plus routes,
navigation activation, dashboard and city-page integration.

When testing is authorized, priority paths are: business creation + capital (economy legs and
compensation), business work listing -> apply -> accept (treasury escrow lock) -> submit -> approve
(unlock/debit/credit), payroll idempotency, business product sale settling to the treasury,
ownership transfer consent flow, closure guards, and privacy filtering of the public team list.

## Social Discovery Upgrade (2026-09) — needs smoke testing
backend:
  - task: "Profile depth: deep interests, quick answers, prompts, places, region, nationality"
    implemented: true
    working: "NA"
    file: "backend/app/services/profile_service.py, config.py, models.py"
    needs_retesting: true
  - task: "Location discovery: country/region/city/destination filters, approx km distance (NEARBY, WITHIN_25/50/100), distance_band"
    implemented: true
    working: "NA"
    file: "backend/app/services/discovery_service.py, location_service.py, routers/people.py"
    needs_retesting: true
  - task: "Daily discovery: /api/discover/daily, /daily/question, POST /daily/answer; /discover/home includes daily; /discover/locations"
    implemented: true
    working: "NA"
    file: "backend/app/services/daily_service.py"
    needs_retesting: true
  - task: "People-like-you sections, in_common, explained starters; demo is_demo hard guards (interest/message/connect/invite)"
    implemented: true
    working: "NA"
    file: "backend/app/services/matching_service.py, social_service.py, dating_service.py, experience_service.py"
    needs_retesting: true
  - task: "Public SEO API: /api/public/{cities,city/{slug},interest/{slug},experience/{id},daily-question,share/*}"
    implemented: true
    working: "NA"
    file: "backend/app/routers/public.py"
    needs_retesting: true
frontend:
  - task: "Discover filter bottom sheet/side panel, location presets per mode, partner intents, swipe rails"
    implemented: true
    working: "NA"
    file: "frontend/src/pages/Discover.jsx"
    needs_retesting: true
  - task: "Home daily set + right rail; MyProfile prompts/quick answers/places/TagPicker; PersonProfile depth; Messages explained starters"
    implemented: true
    working: "NA"
    file: "frontend/src/pages/Dashboard.jsx, MyProfile.jsx, PersonProfile.jsx, components/people/ProfileDepth.jsx"
    needs_retesting: true
  - task: "Public SEO pages: /meet-people /make-friends /travel-friends /activity-partners /social-discovery /people/:city /dating/:city /interests/:slug /e/:id, homepage sections, FAQ"
    implemented: true
    working: "NA"
    file: "frontend/src/pages/marketing/SeoPages.jsx, Home.jsx, constants/marketing.js"
    needs_retesting: true

## SEO + Growth pass (2026-09) — needs smoke testing
  - Build-time pre-render (frontend/scripts/prerender.js, hooked in `yarn build`): 36 public pages, unique head tags, canonical https://alexanders.life
  - Personal invites: GET /api/invites/me, POST /api/invites/claim, public GET /api/public/invites/{code}, POST .../open, .../signup-started; /join/:code page; /invite page; Home invite card
  - Profile share (public profiles only): GET /api/public/profile/{aid}, /api/public/share/profile/{aid} (noindex)
  - Photo upload one-time real verification (existing endpoints /api/avatar upload + /api/people/me/photos)
