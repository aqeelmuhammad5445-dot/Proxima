"""app/supabase.py: headers, error handling and token verification.

No network is used: httpx.AsyncClient is given a MockTransport.
"""
import asyncio
import logging

import httpx
import pytest
from fastapi import HTTPException

from app import supabase as supabase_module
from tests.conftest import USER_ID


def use_transport(monkeypatch, handler):
    real_async_client = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(supabase_module.httpx, "AsyncClient", client_factory)


# ---------- supabase_request ----------


def test_request_sends_secret_key_as_apikey_only(monkeypatch):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=[{"id": 1, "name": "BIEK"}])

    use_transport(monkeypatch, handler)
    result = asyncio.run(
        supabase_module.supabase_request("GET", "boards", params={"select": "id,name"}, prefer="count=exact")
    )

    assert result == [{"id": 1, "name": "BIEK"}]
    request = seen[0]
    assert request.url.path == "/rest/v1/boards"
    assert request.url.params["select"] == "id,name"
    assert request.headers["apikey"] == "test-service-role-key"
    assert "authorization" not in request.headers
    assert request.headers["prefer"] == "count=exact"


def test_request_error_is_logged_but_hidden_from_client(monkeypatch, caplog):
    def handler(request):
        return httpx.Response(400, json={"message": "relation secret_table does not exist"})

    use_transport(monkeypatch, handler)
    with caplog.at_level(logging.ERROR):
        with pytest.raises(HTTPException) as error:
            asyncio.run(supabase_module.supabase_request("GET", "boards"))

    assert error.value.status_code == 502
    assert error.value.detail == "Database request failed."
    assert "secret_table" in caplog.text


def test_request_returns_none_for_empty_response(monkeypatch):
    use_transport(monkeypatch, lambda request: httpx.Response(204))
    assert asyncio.run(supabase_module.supabase_request("PATCH", "notes", body={"status": "done"})) is None


def test_request_rejects_invalid_json(monkeypatch):
    use_transport(monkeypatch, lambda request: httpx.Response(200, text="not json"))
    with pytest.raises(HTTPException) as error:
        asyncio.run(supabase_module.supabase_request("GET", "boards"))
    assert error.value.status_code == 502


def test_request_fails_fast_when_keys_are_placeholders(monkeypatch):
    def handler(request):
        raise AssertionError("No request should be sent without real configuration.")

    use_transport(monkeypatch, handler)
    monkeypatch.setattr(supabase_module, "SUPABASE_SERVICE_ROLE_KEY", "PASTE_SECRET_KEY_HERE")
    with pytest.raises(HTTPException) as error:
        asyncio.run(supabase_module.supabase_request("GET", "boards"))
    assert error.value.status_code == 503


# ---------- network failures ----------


@pytest.fixture
def no_retry_delay(monkeypatch):
    monkeypatch.setattr(supabase_module, "RETRY_DELAY_SECONDS", 0)


def test_connect_timeout_is_retried_then_succeeds(monkeypatch, no_retry_delay):
    attempts = []

    def handler(request):
        attempts.append(request)
        if len(attempts) == 1:
            raise httpx.ConnectTimeout("timed out", request=request)
        return httpx.Response(200, json=[{"id": 1, "name": "BIEK"}])

    use_transport(monkeypatch, handler)
    result = asyncio.run(supabase_module.supabase_request("GET", "boards"))

    assert result == [{"id": 1, "name": "BIEK"}]
    assert len(attempts) == 2


def test_connect_failure_returns_503_after_all_retries(monkeypatch, no_retry_delay):
    attempts = []

    def handler(request):
        attempts.append(request)
        raise httpx.ConnectError("connection refused", request=request)

    use_transport(monkeypatch, handler)
    with pytest.raises(HTTPException) as error:
        asyncio.run(supabase_module.supabase_request("GET", "boards"))

    assert error.value.status_code == 503
    assert error.value.detail == "Database is unreachable. Please try again."
    assert len(attempts) == supabase_module.CONNECT_RETRIES + 1


def test_read_timeout_is_not_retried(monkeypatch, no_retry_delay):
    # The request may already have reached Supabase, so it must not be sent twice.
    attempts = []

    def handler(request):
        attempts.append(request)
        raise httpx.ReadTimeout("no response", request=request)

    use_transport(monkeypatch, handler)
    with pytest.raises(HTTPException) as error:
        asyncio.run(supabase_module.supabase_request("POST", "notes", body={"status": "processing"}))

    assert error.value.status_code == 503
    assert len(attempts) == 1


def test_verify_access_token_returns_503_when_supabase_is_unreachable(monkeypatch, no_retry_delay):
    def handler(request):
        raise httpx.ConnectTimeout("timed out", request=request)

    use_transport(monkeypatch, handler)
    with pytest.raises(HTTPException) as error:
        asyncio.run(supabase_module.verify_access_token("student-token"))

    # 503, not 401: the student's session may be fine; Supabase just could not be reached.
    assert error.value.status_code == 503


# ---------- verify_access_token ----------


def test_verify_access_token_returns_user(monkeypatch):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"id": USER_ID, "email": "student@example.com"})

    use_transport(monkeypatch, handler)
    user = asyncio.run(supabase_module.verify_access_token("student-token"))

    assert user["id"] == USER_ID
    request = seen[0]
    assert request.url.path == "/auth/v1/user"
    assert request.headers["apikey"] == "test-anon-key"
    assert request.headers["authorization"] == "Bearer student-token"


def test_verify_access_token_rejects_invalid_session(monkeypatch):
    use_transport(monkeypatch, lambda request: httpx.Response(401, json={"message": "invalid JWT"}))
    with pytest.raises(HTTPException) as error:
        asyncio.run(supabase_module.verify_access_token("expired-token"))
    assert error.value.status_code == 401


def test_verify_access_token_rejects_user_without_id(monkeypatch):
    use_transport(monkeypatch, lambda request: httpx.Response(200, json={"email": "student@example.com"}))
    with pytest.raises(HTTPException) as error:
        asyncio.run(supabase_module.verify_access_token("odd-token"))
    assert error.value.status_code == 401
