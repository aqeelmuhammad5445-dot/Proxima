"""get_current_user: who is allowed in, and where the user id comes from."""
from fastapi import HTTPException

from app import auth
from tests.conftest import USER_ID


def test_missing_authorization_header_returns_401(anonymous_client, fake_db):
    response = anonymous_client.get("/api/profile")
    assert response.status_code == 401
    assert fake_db.calls == []


def test_non_bearer_header_returns_401(anonymous_client, fake_db):
    response = anonymous_client.get("/api/profile", headers={"Authorization": "Basic abc123"})
    assert response.status_code == 401
    assert fake_db.calls == []


def test_rejected_token_returns_401(anonymous_client, fake_db, monkeypatch):
    async def reject(token):
        raise HTTPException(status_code=401, detail="Your Supabase session is invalid or expired.")

    monkeypatch.setattr(auth, "verify_access_token", reject)
    response = anonymous_client.get("/api/profile", headers={"Authorization": "Bearer expired-token"})
    assert response.status_code == 401
    assert fake_db.calls == []


def test_valid_token_is_verified_and_its_user_id_is_used(anonymous_client, fake_db, monkeypatch):
    seen_tokens = []

    async def accept(token):
        seen_tokens.append(token)
        return {"id": USER_ID}

    monkeypatch.setattr(auth, "verify_access_token", accept)
    fake_db.respond("GET", "user_profiles", [{"board_id": 1, "class_id": 2, "group_id": 3}])

    response = anonymous_client.get("/api/profile", headers={"Authorization": "Bearer good-token"})

    assert response.status_code == 200
    assert seen_tokens == ["good-token"]
    assert fake_db.calls[0].params["user_id"] == f"eq.{USER_ID}"
