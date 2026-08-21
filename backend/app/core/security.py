"""Shared-secret API key authentication.

Simple by design: a single API key checked via constant-time comparison
against a header. Sufficient to keep a portfolio deployment from being an
open proxy to your Groq bill and database — swap for OAuth2/JWT if this
ever needs real multi-tenant user auth.
"""

import hmac

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


async def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    settings = get_settings()

    if not settings.API_KEY:
        # No key configured (e.g. local dev) -> auth is a no-op. Fine for a
        # portfolio project; production would fail closed here instead.
        return

    if x_api_key is None or not hmac.compare_digest(x_api_key, settings.API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key.",
        )
