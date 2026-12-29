"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse, Response
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from openpackage.config import get_settings
from openpackage.db import engine

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")


@app.get("/health/live", tags=["health"])
async def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
async def ready() -> dict[str, str] | Response:
    redis = Redis.from_url(settings.redis_url)
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        await redis.ping()
    except (SQLAlchemyError, RedisError, OSError):
        return JSONResponse(status_code=503, content={"status": "not_ready"})
    finally:
        await redis.aclose()
    return {"status": "ready"}
