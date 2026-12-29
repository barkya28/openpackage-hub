# Architecture

## Shape

OpenPackage Hub starts as a modular monolith. One deployable API owns the PostgreSQL database and exposes versioned REST endpoints. Modules communicate through application services and explicit repository interfaces; they do not reach into another module's tables through ad hoc queries.

```mermaid
flowchart LR
    CLI[Typer CLI] --> API[FastAPI /api/v1]
    API --> Auth[Identity and access]
    API --> Registry[Packages and releases]
    API --> Discovery[Search and reviews]
    API --> Storage[Artifact service]
    Auth --> PG[(PostgreSQL)]
    Registry --> PG
    Discovery --> PG
    Storage --> PG
    Storage --> S3[(MinIO / S3)]
    API -. cache .-> Redis[(Redis)]
    Registry -. jobs .-> Broker[RabbitMQ]
    Broker --> Worker[Celery worker]
    Worker --> PG
    Worker --> S3
```

## Module boundaries

- `identity`: users, roles, credentials, personal access tokens, and authorization.
- `developers`: developer profile and ownership policy.
- `packages`: package metadata, categories, dependencies, and lifecycle.
- `releases`: semantic versions, channels, publication state, and release notes.
- `artifacts`: object storage interface, checksum and upload policy, signed downloads.
- `discovery`: PostgreSQL full-text search, filters, and cache policy.
- `reviews`: one review per user and package, reports, moderation.
- `analytics`: download event ingestion and aggregate queries.
- `operations`: health, metrics, audit records, and cross-cutting request context.

The API layer validates input and delegates to services. Services own transaction boundaries and call repositories. SQLAlchemy models represent persistence only. Object storage is accessed behind an artifact storage protocol so MinIO can be replaced without changing package services.

## Data and consistency

PostgreSQL is authoritative. Package slugs and `(package_id, version)` are unique. Releases move through a constrained lifecycle and are published transactionally with their metadata. Artifact bytes are stored by opaque generated key; the database stores checksum, size, media type, and review state. Uploads are never executed. Redis is an expendable cache and rate-limit store. Cache invalidation follows successful database commits.

Asynchronous work will use Celery with RabbitMQ for tasks that can be retried independently. A transactional outbox will be added only when a concrete cross-system delivery path needs atomic event publication. Workers must be idempotent and bounded by retry policy.

## Extraction path

If independent scaling or ownership becomes necessary, extract a module behind its service interface and publish versioned events for cross-service updates. Begin with artifact delivery or analytics, which have distinct scaling profiles. Keep PostgreSQL ownership explicit during transition; avoid shared-table writes between services.

## Security notes

Passwords use an adaptive password hash. Access tokens are short lived; refresh credentials and publishing tokens are revocable and stored as hashes. Authorization is checked against package ownership on every mutation. Downloads require approved release/artifact state and return short-lived signed URLs. Upload size and media type are constrained, object keys are generated server-side, and uploaded bytes are treated as untrusted data.
