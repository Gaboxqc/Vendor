"""What the engine's tests share: a fake Gabox API that answers like the real one and remembers
what it was sent. No test reaches the network or a database."""

import json
import secrets
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest

from app.search import api_client

SECRET = secrets.token_urlsafe(16)  # made fresh for each test run


@dataclass
class FakeApi:
    """`runs` is what `/engine/start` answers; None means no search is due. Every result sent is
    kept in `sent`, by run id. A site sent as ok counts as many products as it carried."""

    runs: list[dict[str, Any]] | None = field(
        default_factory=lambda: [
            {"id": 1, "site": "Siman"}, {"id": 2, "site": "Walmart"}, {"id": 3, "site": "DealNews"},
        ]
    )
    sent: dict[int, dict[str, Any]] = field(default_factory=dict)
    secrets_seen: list[str | None] = field(default_factory=list)
    fail_with: int | None = None

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.secrets_seen.append(request.headers.get("x-search-secret"))
        if self.fail_with is not None:
            return httpx.Response(self.fail_with)
        if request.url.path.endswith("/engine/start"):
            if self.runs is None:
                return httpx.Response(200, json={"started": False, "runs": []})
            return httpx.Response(200, json={"started": True, "runs": self.runs})
        run_id = int(request.url.path.rsplit("/", 1)[1])
        body = json.loads(request.content)
        self.sent[run_id] = body
        site = next(run["site"] for run in self.runs or [] if run["id"] == run_id)
        found = body.get("deals") or body.get("shop_items") or []
        ok = body["ok"] and bool(found)
        message = body.get("message", "") if body["ok"] is False else ""
        if body["ok"] and not found:
            message = "answered with zero products"
        return httpx.Response(
            200, json={"site": site, "ok": ok, "count": len(found) if ok else 0, "message": message}
        )

    def client(self) -> httpx.Client:
        return api_client(httpx.MockTransport(self.handle))


@pytest.fixture
def fake_api(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeApi]:
    monkeypatch.setenv("SEARCH_SECRET", SECRET)
    monkeypatch.setenv("VENDOR_API_URL", "https://api.test/vendor/api")
    yield FakeApi()
