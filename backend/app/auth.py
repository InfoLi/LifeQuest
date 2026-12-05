"""Single-user password login with an HMAC-signed session cookie."""

import hashlib
import hmac
import time
from collections import deque

from fastapi import HTTPException, Request

COOKIE = "lq_session"


def _key(secret: str, password: str) -> bytes:
    # Changing the password invalidates every existing session.
    return hashlib.sha256(f"{secret}:{password}".encode()).digest()


def make_token(secret: str, password: str, days: int) -> str:
    expires = str(int(time.time()) + days * 86400)
    sig = hmac.new(_key(secret, password), expires.encode(), hashlib.sha256).hexdigest()
    return f"{expires}.{sig}"


def verify_token(secret: str, password: str, token: str | None) -> bool:
    if not token or "." not in token or not password:
        return False
    expires, _, sig = token.partition(".")
    expected = hmac.new(_key(secret, password), expires.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return False
    return expires.isdigit() and int(expires) > time.time()


def check_password(given: str, actual: str) -> bool:
    return bool(actual) and hmac.compare_digest(given.encode(), actual.encode())


class LoginLimiter:
    """At most `limit` failed logins per `window` seconds (single user, so one global bucket)."""

    def __init__(self, limit: int = 10, window: int = 600) -> None:
        self.limit, self.window = limit, window
        self.failures: deque[float] = deque()

    def _prune(self) -> None:
        cutoff = time.time() - self.window
        while self.failures and self.failures[0] < cutoff:
            self.failures.popleft()

    def blocked(self) -> bool:
        self._prune()
        return len(self.failures) >= self.limit

    def fail(self) -> None:
        self.failures.append(time.time())


async def require_auth(request: Request) -> None:
    cfg = request.app.state.settings
    if not verify_token(cfg.secret, cfg.password, request.cookies.get(COOKIE)):
        raise HTTPException(status_code=401, detail="请先登录")
