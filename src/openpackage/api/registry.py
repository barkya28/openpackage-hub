"""Developer profile, package, and release endpoints."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from openpackage.api.auth import get_current_user
from openpackage.db import get_session
from openpackage.models import Artifact, Developer, Package, Release, Role, User, UserRole
from openpackage.schemas import (
    DeveloperCreate,
    PackageCreate,
    PackageResponse,
    PackageUpdate,
    ReleaseCreate,
    ReleaseResponse,
)

router = APIRouter(prefix="/api/v1", tags=["packages and releases"])


async def _developer_for_user(session: AsyncSession, user_id: UUID) -> Developer:
    developer = await session.scalar(select(Developer).where(Developer.user_id == user_id))
    if developer is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Create a developer profile first"
        )
    return developer


async def _owned_package(session: AsyncSession, slug: str, user_id: UUID) -> Package:
    package = await session.scalar(
        select(Package)
        .join(Developer, Package.developer_id == Developer.id)
        .where(Package.slug == slug, Developer.user_id == user_id)
    )
    if package is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Package not found")
    return package


@router.post("/developers/me", status_code=status.HTTP_201_CREATED)
async def create_developer_profile(
    payload: DeveloperCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str | UUID]:
    existing = await session.scalar(select(Developer.id).where(Developer.user_id == user.id))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Developer profile already exists"
        )
    slug_used = await session.scalar(select(Developer.id).where(Developer.slug == payload.slug))
    if slug_used is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Developer slug is already in use"
        )
    role = await session.scalar(select(Role).where(Role.name == "developer"))
    if role is None:
        role = Role(id=2, name="developer")
        session.add(role)
        await session.flush()
    session.add(Developer(user_id=user.id, display_name=payload.display_name, slug=payload.slug))
    session.add(UserRole(user_id=user.id, role_id=role.id))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Developer profile conflicts with existing data",
        ) from None
    developer = await session.scalar(select(Developer).where(Developer.user_id == user.id))
    assert developer is not None
    return {"id": developer.id, "display_name": developer.display_name, "slug": developer.slug}


@router.get("/packages", response_model=list[PackageResponse])
async def list_packages(
    q: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
) -> list[Package]:
    statement = (
        select(Package).where(Package.is_archived.is_(False)).order_by(Package.created_at.desc())
    )
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            Package.name.ilike(pattern) | Package.description.ilike(pattern)
        )
    result = await session.scalars(statement.offset(offset).limit(limit))
    return list(result)


@router.post("/packages", response_model=PackageResponse, status_code=status.HTTP_201_CREATED)
async def create_package(
    payload: PackageCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Package:
    developer = await _developer_for_user(session, user.id)
    package = Package(developer_id=developer.id, **payload.model_dump())
    session.add(package)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Package slug is already in use"
        ) from None
    await session.refresh(package)
    return package


@router.get("/packages/{slug}", response_model=PackageResponse)
async def get_package(slug: str, session: AsyncSession = Depends(get_session)) -> Package:
    package = await session.scalar(
        select(Package).where(Package.slug == slug, Package.is_archived.is_(False))
    )
    if package is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Package not found")
    return package


@router.patch("/packages/{slug}", response_model=PackageResponse)
async def update_package(
    slug: str,
    payload: PackageUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Package:
    package = await _owned_package(session, slug, user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(package, field, value)
    await session.commit()
    await session.refresh(package)
    return package


@router.delete("/packages/{slug}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_package(
    slug: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> None:
    package = await _owned_package(session, slug, user.id)
    package.is_archived = True
    await session.commit()


@router.get("/packages/{slug}/releases", response_model=list[ReleaseResponse])
async def list_releases(slug: str, session: AsyncSession = Depends(get_session)) -> list[Release]:
    package = await session.scalar(
        select(Package.id).where(Package.slug == slug, Package.is_archived.is_(False))
    )
    if package is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Package not found")
    result = await session.scalars(
        select(Release)
        .where(Release.package_id == package, Release.status == "published")
        .order_by(Release.created_at.desc())
    )
    return list(result)


@router.post(
    "/packages/{slug}/releases", response_model=ReleaseResponse, status_code=status.HTTP_201_CREATED
)
async def create_release(
    slug: str,
    payload: ReleaseCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Release:
    package = await _owned_package(session, slug, user.id)
    if package.is_archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Archived packages cannot receive releases"
        )
    release = Release(package_id=package.id, **payload.model_dump())
    session.add(release)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="This package version already exists"
        ) from None
    await session.refresh(release)
    return release


@router.get("/packages/{slug}/releases/{version}", response_model=ReleaseResponse)
async def get_release(
    slug: str, version: str, session: AsyncSession = Depends(get_session)
) -> Release:
    release = await session.scalar(
        select(Release)
        .join(Package, Release.package_id == Package.id)
        .where(
            Package.slug == slug,
            Package.is_archived.is_(False),
            Release.version == version,
            Release.status == "published",
        )
    )
    if release is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Published release not found"
        )
    return release


@router.post("/packages/{slug}/releases/{version}/publish", response_model=ReleaseResponse)
async def publish_release(
    slug: str,
    version: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Release:
    package = await _owned_package(session, slug, user.id)
    release = await session.scalar(
        select(Release).where(Release.package_id == package.id, Release.version == version)
    )
    if release is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Release not found")
    if release.status == "published":
        return release
    approved_artifact = await session.scalar(
        select(Artifact.id).where(
            Artifact.release_id == release.id, Artifact.moderation_state == "approved"
        )
    )
    if approved_artifact is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A release needs an approved artifact before publication",
        )
    release.status = "published"
    release.published_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(release)
    return release
