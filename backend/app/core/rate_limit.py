import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.config import get_settings
from app.core.exceptions import RateLimitError


class InMemoryRateLimiter:
    """Rate limiter por janela deslizante (pronto para ser substituido por Redis)."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._buckets[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise RateLimitError(
                "Muitas requisicoes em um curto intervalo. Aguarde alguns instantes e tente novamente."
            )
        bucket.append(now)

    def reset(self) -> None:
        self._buckets.clear()


rate_limiter = InMemoryRateLimiter()


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def auth_rate_limit_dependency(request: Request) -> None:
    settings = get_settings()
    if settings.is_testing:
        return
    ip = get_client_ip(request)
    rate_limiter.check(
        key=f"auth:{ip}:{request.url.path}",
        max_requests=settings.rate_limit_auth_per_minute,
        window_seconds=60,
    )


def expensive_rate_limit_dependency(request: Request) -> None:
    """Protege endpoints custosos (IA, uploads e exportacoes PDF/DOCX) contra abuso."""
    settings = get_settings()
    if settings.is_testing:
        return
    ip = get_client_ip(request)
    rate_limiter.check(
        key=f"expensive:{ip}:{request.url.path}",
        max_requests=max(10, settings.rate_limit_default_per_minute // 3),
        window_seconds=60,
    )
