"""`POST /api/search/run`, the scheduler's trigger. The Gabox API is the fake in conftest.py and
the sites are saved pages, so nothing reaches the network."""

import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api import get_api, get_readers
from app.main import app
from tests.conftest import SECRET, FakeApi
from tests.test_search import readers


@pytest.fixture
def client(fake_api: FakeApi) -> Iterator[TestClient]:
    app.dependency_overrides[get_api] = fake_api.client
    app.dependency_overrides[get_readers] = readers
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.parametrize("headers", [{}, {"X-Search-Secret": "wrong"}, {"X-Search-Secret": ""}])
def test_a_search_without_the_secret_is_refused(
    client: TestClient, fake_api: FakeApi, headers: dict[str, str]
) -> None:
    response = client.post("/api/search/run", headers=headers)

    assert response.status_code == 401
    assert response.json()["code"] == "wrong_secret"
    assert fake_api.secrets_seen == []


def test_no_secret_on_the_server_refuses_every_search(
    client: TestClient, fake_api: FakeApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SEARCH_SECRET")

    response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})

    assert response.status_code == 401
    assert fake_api.secrets_seen == []


def test_the_secret_starts_a_search(
    client: TestClient, fake_api: FakeApi, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="app")

    response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})

    assert response.status_code == 202
    assert response.json() == {"started": True}
    # The test client waits for the background search, which read the saved pages.
    assert sorted(fake_api.sent) == [1, 2, 3]
    finished = [r.getMessage() for r in caplog.records if "Search finished" in r.getMessage()]
    assert finished == ["Search finished: Siman ok, 4; Walmart ok, 3; DealNews ok, 12"]


def test_a_search_that_is_not_due_does_not_start(client: TestClient, fake_api: FakeApi) -> None:
    fake_api.runs = None

    response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})

    assert response.status_code == 202
    assert response.json() == {"started": False}
    assert fake_api.sent == {}


def test_an_api_that_does_not_answer_is_a_502(client: TestClient, fake_api: FakeApi) -> None:
    fake_api.fail_with = 503

    response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})

    assert response.status_code == 502
    assert response.json()["code"] == "api_unreachable"


def test_the_app_messages_reach_the_server_log() -> None:
    """Render keeps what the app writes to standard error. Uvicorn only sets up its own loggers,
    so the app's info messages, such as a finished search, need a handler of their own."""
    logger = logging.getLogger("app.api.search")

    assert logger.isEnabledFor(logging.INFO)
    assert logging.getLogger("app").handlers


def test_errors_have_a_code_and_a_message(client: TestClient) -> None:
    response = client.get("/api/nothing-here")

    assert response.status_code == 404
    assert response.json() == {"code": "not_found", "message": "Not Found"}
