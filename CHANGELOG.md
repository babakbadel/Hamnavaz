## 2026-12-19 · HN-001-003 · Band recruitment

- Add member-only matching, targeted invitations, applications, recipient decisions, roster changes and notifications. Existing groups remain unlisted until they have an explicit plan.
- Add a 22-instrument seed, five self-assessed levels, catalog-driven discovery, RTL group screens, local Vazirmatn assets and a dedicated local SQLite launcher.
- Include concurrent decision tests and two-context browser checks. Publishing and production migration are pending.

## 2026-10-25 — Release gate repair

- Fix profile create/update integration, shared API usage, browser profile loading, and profile UUID links for collaboration/messages.
- Fix presence timestamp handling, typed UUID route parameters, and instrument/skill filtering; connect discovery controls to real search.
- Add messages/index migration, migrate isolated test databases, and remove startup schema creation.
- Add production JWT/CORS fail-closed checks and configurable Google callback.
- Add frontend lockfile, API-boundary check, assertions for API regression, real two-user flow tests and desktop/mobile browser coverage.
- Consolidate CI and deployment adapters; check smoke JSON contracts and the deployed backend commit after deployment completion.
- Document required Vercel root/service settings, persistent-database blocker and rollback considerations.

# Hamnavaz — Changelog

## 2026-08-22

### Product integration

- Replaced Home's hard-coded online musician cards with the canonical `/search/musicians?online=true` API contract.
- Added loading, empty and API-error states instead of silently showing fake online users.
- Online musician cards now use API profile IDs, display names, city data and avatar URLs and link to the musician route.
- Extended musician discovery API support so the public Home filter labels (`city`, `instrument`, `skill`, `style`) are no longer silently ignored.
- Added Persian skill aliases for the normalized musician instrument levels.
- Kept style filtering backward-compatible through the existing text-search fields until a normalized style domain is introduced.
- Extended the typed frontend API client with the same discovery filter aliases.

### Architecture / Reliability

- Added explicit strict TypeScript configuration for the Next.js App Router.
- Added production security response headers and disabled the Next.js powered-by header.
- Consolidated the frontend API URL configuration and introduced typed API errors.
- Added server-derived musician presence using `users.last_seen_at` with a five-minute online window.
- Added an Alembic migration and regression coverage for the presence contract.
- Removed duplicate frontend CI execution and updated GitHub Actions runtimes to current major versions.
- Hardened CI permissions to read-only repository access.
- Expanded scheduled production smoke checks to cover frontend routes, security headers and protected API boundaries.
- Extended architecture decisions with the production boundary and presence semantics.
- Added a dedicated frontend CI gate for Node 22, `npm ci`, TypeScript typechecking and the production Next.js build.

### Verification baseline

- The latest discovery integration commit has a Vercel status currently pending; it must reach `SUCCESS` before the change is considered production-verified.
- Full local execution could not be run from the current assistant runtime because outbound GitHub DNS/network access is unavailable; CI/Vercel remains the authoritative remote execution path.

### Agent coordination

- Shared production integration audit is maintained in `AUDIT_2026-08-22.md`.
- Grok and ChatGPT must use `main` plus the audit/project-memory files as the shared source of truth.

## 2026-08-21

### Added

- Added `PROJECT_MEMORY.md` as persistent project context.
- Added `DECISIONS.md` for durable architecture/product decisions.
- Established a repository-backed continuity workflow for future ChatGPT development sessions.

### Repository state before memory setup

Recent UI commits included:

- Home neon styling
- Animated neon accents on Home
- Animated neon borders on musician profile
- Premium responsive musician profile
- Home all-instruments continuation card

## Rule for future entries

Record meaningful feature, architecture, deployment, bug-fix and product changes here. Do not record every trivial formatting change.
