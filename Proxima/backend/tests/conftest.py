"""Shared test setup.

The tests never talk to the real Supabase project: fake settings are set
before the app is imported, and every database call is replaced by
FakeSupabase below.
"""
import os

# Must run before any `app.*` import so app/config.py picks these up.
# load_dotenv() does not override variables that are already set,
# so the real backend/.env is never used during tests.
os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ["SUPABASE_ANON_KEY"] = "test-anon-key"
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = "test-service-role-key"
os.environ["FRONTEND_ORIGIN"] = "http://localhost:3000"

from dataclasses import dataclass  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.auth import get_current_user  # noqa: E402
from app.routers import navigation, notes  # noqa: E402

USER_ID = "11111111-1111-1111-1111-111111111111"
OTHER_USER_ID = "22222222-2222-2222-2222-222222222222"
NOTE_ID = "33333333-3333-3333-3333-333333333333"


@dataclass
class Call:
    method: str
    table: str
    params: dict[str, str]
    body: Any
    prefer: str | None


class FakeSupabase:
    """Stands in for app.supabase.supabase_request.

    Use respond(method, table, value, ...) to set what a call returns.
    With several values, each call takes the next one; the last value repeats.
    An Exception value is raised instead of returned.
    Any call without a prepared response fails the test.
    """

    def __init__(self) -> None:
        self.calls: list[Call] = []
        self._responses: dict[tuple[str, str], list[Any]] = {}

    def respond(self, method: str, table: str, *values: Any) -> None:
        self._responses[(method, table)] = list(values)

    async def __call__(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        body: Any = None,
        prefer: str | None = None,
    ) -> Any:
        self.calls.append(Call(method, table, dict(params or {}), body, prefer))
        queue = self._responses.get((method, table))
        if not queue:
            raise AssertionError(f"Unexpected Supabase call: {method} {table}")
        value = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(value, Exception):
            raise value
        return value

    def calls_to(self, method: str, table: str) -> list[Call]:
        return [call for call in self.calls if call.method == method and call.table == table]


def build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(navigation.router)
    app.include_router(notes.router)
    return app


@pytest.fixture
def fake_db(monkeypatch: pytest.MonkeyPatch) -> FakeSupabase:
    fake = FakeSupabase()
    monkeypatch.setattr(navigation, "supabase_request", fake)
    monkeypatch.setattr(notes, "supabase_request", fake)
    return fake


@pytest.fixture
def client(fake_db: FakeSupabase):
    """A client that is already signed in as USER_ID."""
    app = build_app()
    app.dependency_overrides[get_current_user] = lambda: {"id": USER_ID}
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def anonymous_client(fake_db: FakeSupabase):
    """A client that goes through the real get_current_user check."""
    with TestClient(build_app()) as test_client:
        yield test_client
