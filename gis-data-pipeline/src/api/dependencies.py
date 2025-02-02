import time
from collections import defaultdict
from collections.abc import AsyncGenerator

from fastapi import Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.database import get_db
from src.logging_config import get_logger

logger = get_logger(__name__)

# in-memory store keyed by client IP: {ip: [monotonic_timestamp, ...]}
_request_log: dict[str, list[float]] = defaultdict(list)


def _sliding_window_check(
    store: dict,
    key: str,
    limit: int,
    window_seconds: float,
    error_detail: str,
) -> None:
    now = time.monotonic()
    store[key] = [t for t in store.get(key, []) if t > now - window_seconds]
    if len(store[key]) >= limit:
        raise HTTPException(status_code=429, detail=error_detail)
    store[key].append(now)


async def verify_api_key(x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key is None or x_api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return x_api_key


class RateLimiter:
    def __init__(self, requests_per_minute: int) -> None:
        self.requests_per_minute = requests_per_minute
        self.window = 60.0

    def __call__(self, request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window_start = now - self.window

        timestamps = _request_log[client_ip]
        # Keep only timestamps within the current sliding window
        valid = [t for t in timestamps if t > window_start]
        _request_log[client_ip] = valid

        if len(valid) >= self.requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )

        _request_log[client_ip].append(now)


rate_limiter = RateLimiter(settings.RATE_LIMIT_PER_MINUTE)


# Named alias so tests can override via app.dependency_overrides[get_db_dep]
async def get_db_dep() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db():
        yield session
