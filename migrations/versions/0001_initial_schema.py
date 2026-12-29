"""Initial normalized marketplace schema.

Revision ID: 0001_initial_schema
Revises:
"""

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE TABLE users (id UUID PRIMARY KEY, email VARCHAR(320) NOT NULL UNIQUE, password_hash VARCHAR(255) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute("CREATE TABLE roles (id SERIAL PRIMARY KEY, name VARCHAR(40) NOT NULL UNIQUE)")
    op.execute(
        "INSERT INTO roles (id, name) VALUES (1, 'consumer'), (2, 'developer'), (3, 'administrator') ON CONFLICT (name) DO NOTHING"
    )
    op.execute("SELECT setval(pg_get_serial_sequence('roles', 'id'), (SELECT max(id) FROM roles))")
    op.execute(
        "CREATE TABLE user_roles (user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE, role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE, PRIMARY KEY (user_id, role_id))"
    )
    op.execute(
        "CREATE TABLE personal_access_tokens (id UUID PRIMARY KEY, user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE, name VARCHAR(100) NOT NULL, token_digest VARCHAR(128) NOT NULL UNIQUE, expires_at TIMESTAMPTZ, revoked_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute("CREATE INDEX ix_personal_access_tokens_user_id ON personal_access_tokens(user_id)")
    op.execute(
        "CREATE TABLE developers (id UUID PRIMARY KEY, user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE RESTRICT, display_name VARCHAR(120) NOT NULL, slug VARCHAR(80) NOT NULL UNIQUE, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute(
        "CREATE TABLE packages (id UUID PRIMARY KEY, developer_id UUID NOT NULL REFERENCES developers(id) ON DELETE RESTRICT, name VARCHAR(120) NOT NULL, slug VARCHAR(140) NOT NULL UNIQUE, description TEXT NOT NULL DEFAULT '', license_id VARCHAR(80), supported_os JSONB NOT NULL DEFAULT '[]'::jsonb, supported_architectures JSONB NOT NULL DEFAULT '[]'::jsonb, is_archived BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute("CREATE INDEX ix_packages_developer_id ON packages(developer_id)")
    op.execute("CREATE INDEX ix_packages_visibility_created ON packages(is_archived, created_at)")
    op.execute(
        "CREATE TABLE categories (id SERIAL PRIMARY KEY, name VARCHAR(80) NOT NULL UNIQUE, slug VARCHAR(90) NOT NULL UNIQUE, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute(
        "CREATE TABLE package_categories (package_id UUID NOT NULL REFERENCES packages(id) ON DELETE CASCADE, category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE, PRIMARY KEY (package_id, category_id))"
    )
    op.execute(
        "CREATE TABLE releases (id UUID PRIMARY KEY, package_id UUID NOT NULL REFERENCES packages(id) ON DELETE CASCADE, version VARCHAR(64) NOT NULL, channel VARCHAR(16) NOT NULL DEFAULT 'stable' CHECK (channel IN ('stable', 'beta', 'edge')), status VARCHAR(20) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'quarantined', 'published', 'deprecated', 'withdrawn')), release_notes TEXT NOT NULL DEFAULT '', published_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), CONSTRAINT uq_releases_package_version UNIQUE(package_id, version))"
    )
    op.execute("CREATE INDEX ix_releases_package_published ON releases(package_id, published_at)")
    op.execute(
        "CREATE TABLE artifacts (id UUID PRIMARY KEY, release_id UUID NOT NULL REFERENCES releases(id) ON DELETE CASCADE, object_key VARCHAR(512) NOT NULL UNIQUE, original_filename VARCHAR(255) NOT NULL, media_type VARCHAR(120) NOT NULL, size_bytes BIGINT NOT NULL CHECK (size_bytes >= 0), sha256 VARCHAR(64) NOT NULL, moderation_state VARCHAR(20) NOT NULL DEFAULT 'quarantined' CHECK (moderation_state IN ('quarantined', 'approved', 'rejected')), created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute("CREATE INDEX ix_artifacts_release_state ON artifacts(release_id, moderation_state)")
    op.execute(
        "CREATE TABLE release_dependencies (id UUID PRIMARY KEY, release_id UUID NOT NULL REFERENCES releases(id) ON DELETE CASCADE, package_name VARCHAR(120) NOT NULL, version_constraint VARCHAR(200) NOT NULL, CONSTRAINT uq_release_dependency_name UNIQUE(release_id, package_name))"
    )
    op.execute(
        "CREATE TABLE reviews (id UUID PRIMARY KEY, package_id UUID NOT NULL REFERENCES packages(id) ON DELETE CASCADE, user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE, rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5), body TEXT NOT NULL DEFAULT '', is_hidden BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), CONSTRAINT uq_reviews_package_user UNIQUE(package_id, user_id))"
    )
    op.execute("CREATE INDEX ix_reviews_package_created ON reviews(package_id, created_at)")
    op.execute(
        "CREATE TABLE download_events (id UUID PRIMARY KEY, artifact_id UUID NOT NULL REFERENCES artifacts(id) ON DELETE RESTRICT, user_id UUID REFERENCES users(id) ON DELETE SET NULL, request_id VARCHAR(100), created_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute(
        "CREATE INDEX ix_download_events_artifact_time ON download_events(artifact_id, created_at)"
    )
    op.execute(
        "CREATE TABLE audit_logs (id UUID PRIMARY KEY, actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL, action VARCHAR(100) NOT NULL, target_type VARCHAR(80) NOT NULL, target_id VARCHAR(100) NOT NULL, details JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT now())"
    )
    op.execute(
        "CREATE INDEX ix_audit_logs_target_time ON audit_logs(target_type, target_id, created_at)"
    )


def downgrade() -> None:
    for table in (
        "audit_logs",
        "download_events",
        "reviews",
        "release_dependencies",
        "artifacts",
        "releases",
        "package_categories",
        "categories",
        "packages",
        "developers",
        "personal_access_tokens",
        "user_roles",
        "roles",
        "users",
    ):
        op.execute(f"DROP TABLE {table}")
