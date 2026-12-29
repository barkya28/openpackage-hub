"""FastAPI application entry point."""

from fastapi import FastAPI, HTTPException
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from openpackage.api.auth import router as auth_router
from openpackage.api.registry import router as registry_router
from openpackage.config import get_settings
from openpackage.db import engine

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")
app.include_router(auth_router)
app.include_router(registry_router)


@app.get("/health/live", tags=["health"])
async def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
async def ready() -> dict[str, str]:
    redis = Redis.from_url(settings.redis_url)
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        await redis.ping()
    except (SQLAlchemyError, RedisError, OSError):
        raise HTTPException(status_code=503, detail="Dependencies are not ready") from None
    finally:
        await redis.aclose()
    return {"status": "ready"}
