import asyncio
import logging
from typing import Any

import httpx
from fastapi import HTTPException

from app.config import SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL

# Extra attempts after the first one, used only when the connection could not be opened.
# Retrying is safe then: the request never reached Supabase, so nothing can run twice.
CONNECT_RETRIES = 2
RETRY_DELAY_SECONDS = 0.5
UNREACHABLE_DETAIL = "Database is unreachable. Please try again."


def require_supabase_config() -> None:
    values = (SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY)
    if any(not value or "PASTE_" in value or "your-project-id" in value.lower() for value in values):
        raise HTTPException(
            status_code=503,
            detail="Configure SUPABASE_URL, SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY in backend/.env.",
        )


async def send_with_retry(method: str, url: str, *, timeout: float, **kwargs: Any) -> httpx.Response:
    """Send one HTTP request to Supabase.

    Retries only when the connection could not be opened. Any other network
    failure (for example a read timeout) is not retried, because the request
    may already have been processed. Both cases end in HTTP 503.
    """
    for attempt in range(CONNECT_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                return await client.request(method, url, **kwargs)
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            logging.warning(
                "Could not connect to Supabase (attempt %s of %s): %r",
                attempt + 1,
                CONNECT_RETRIES + 1,
                exc,
            )
            if attempt == CONNECT_RETRIES:
                raise HTTPException(status_code=503, detail=UNREACHABLE_DETAIL) from exc
            await asyncio.sleep(RETRY_DELAY_SECONDS)
        except httpx.HTTPError as exc:
            logging.error("Supabase request failed before a response arrived: %r", exc)
            raise HTTPException(status_code=503, detail=UNREACHABLE_DETAIL) from exc
    raise HTTPException(status_code=503, detail=UNREACHABLE_DETAIL)


async def supabase_request(
    method: str,
    table: str,
    *,
    params: dict[str, str] | None = None,
    body: Any = None,
    prefer: str | None = None,
) -> Any:
    require_supabase_config()
    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    response = await send_with_retry(method, url, timeout=20, params=params, json=body, headers=headers)
    if response.status_code >= 400:
        logging.error("Supabase database request failed (%s): %s", response.status_code, response.text)
        raise HTTPException(status_code=502, detail="Database request failed.")
    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Supabase returned an invalid response.") from exc


async def verify_access_token(access_token: str) -> dict[str, Any]:
    require_supabase_config()
    headers = {
        "apikey": SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {access_token}",
    }
    response = await send_with_retry("GET", f"{SUPABASE_URL}/auth/v1/user", timeout=15, headers=headers)
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Your Supabase session is invalid or expired.")
    try:
        user = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Supabase returned an invalid user session.") from exc
    if not user.get("id"):
        raise HTTPException(status_code=401, detail="Supabase user ID is missing.")
    return user
