# Implementation plan

## Milestones

1. **Foundation and data model** — architecture, project layout, local service definitions, typed settings, SQLAlchemy entities, and Alembic baseline.
2. **Identity and registry** — registration/login, access control, developer ownership, package CRUD, semantic releases, and API tests.
3. **Artifacts** — constrained uploads, checksum verification, quarantine/approval state, signed downloads, and storage integration tests.
4. **Discovery and community** — PostgreSQL search, filters, caching, categories, reviews, and background tasks.
5. **CLI and API usability** — installable Typer client, OpenAPI examples, and end-to-end CLI tests.
6. **Quality and operations** — CI, static checks, security checks, observability, health/readiness, and integration environment.
7. **Performance and release readiness** — reproducible workload and measured baseline, evidence-based optimizations, docs, and release checklist.

## Phase 1 deliverables

- Modular monolith boundaries and extraction path in `ARCHITECTURE.md`.
- Repository scaffold and local PostgreSQL, Redis, RabbitMQ, and MinIO services.
- Initial normalized schema for identity, developer profiles, packages, categories, releases, artifacts, dependencies, reviews, download events, and audit logs.
- Alembic migration entry point and API/health application entry point.

## Phase 2 implementation

- Registration creates a consumer account with an Argon2 password hash; login issues a short-lived JWT and a random refresh token whose SHA-256 digest is persisted.
- Refresh tokens rotate under a database row lock. Logout revokes the supplied refresh token. Access tokens are not stored and expire after 15 minutes by default.
- A signed-in user can create one developer profile. Package writes resolve ownership through the developer row and return 404 for another publisher's package.
- Package creation, listing, retrieval, update, and archival are implemented. Release creation enforces SemVer-shaped input and database uniqueness by package/version. Release publication requires an approved artifact, which arrives in Phase 3.
- Migration `0002_refresh_tokens` adds revocable refresh token storage. The baseline migration seeds fixed consumer/developer/administrator roles.

### Identity and registry design notes

JWTs make normal API authentication stateless; opaque refresh tokens are kept revocable by storing only their digest. Rotation limits the value of a leaked refresh token, while a row lock prevents two simultaneous refresh requests from both succeeding. Passwords are hashed with Argon2 through `pwdlib`. Owner checks are performed in the database query used for each mutation, so clients cannot bypass them by guessing a package identifier.

The current login endpoint accepts JSON. Refresh-token storage supports logout and rotation. Publishing tokens for the CLI, request rate limits, artifact uploads, and full-text search are later milestones. Release versions are parsed with a strict SemVer 2.0.0 implementation; prerelease and build metadata follow the standard parser rules.

### Interview prompts

1. Why store refresh-token digests while signing access tokens as JWTs?
2. What race can occur during refresh-token rotation, and how does a row lock address it?
3. Where is package ownership enforced, and how would you test cross-account writes?
4. Why does package deletion archive the package instead of deleting its release history?
5. What additional checks should occur before a release becomes publicly downloadable?

### Practice exercise

Add a revoke-all-sessions endpoint that revokes all active refresh tokens for the current user. Write an integration test that logs in twice, revokes all sessions, and confirms both refresh tokens are rejected while the account remains usable with a fresh login.

## Initial database model

`users` owns account identity and status. `roles` and `user_roles` model authorization assignments. `personal_access_tokens` stores only token digests. `developers` optionally links a user to a publisher profile. `packages` belongs to a developer; `categories` is many-to-many through `package_categories`. `releases` belongs to a package and is unique by package/version. `artifacts` belongs to a release and records immutable object metadata and moderation state. `release_dependencies` links releases to package names and version constraints. `reviews` is unique by package/user. `download_events` records approved artifact downloads. `audit_logs` records actor, action, target, and structured metadata.

Use foreign keys, uniqueness checks, and indexes to enforce invariants close to the data. Search vector and query-specific indexes will be introduced with the discovery feature migration so they can be benchmarked against real query shapes.

## Acceptance evidence

Each milestone adds focused tests and runnable docs. Performance claims will be reported only after executing a reproducible workload with environment, dataset, and percentile details; no benchmark numbers are pre-claimed.
