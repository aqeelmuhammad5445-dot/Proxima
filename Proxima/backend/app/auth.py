from typing import Any

from fastapi import Header, HTTPException

from app.supabase import verify_access_token


async def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in with Supabase Auth to continue.")
    access_token = authorization.removeprefix("Bearer ").strip()
    if not access_token:
        raise HTTPException(status_code=401, detail="A Supabase access token is required.")
    return await verify_access_token(access_token)
