from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver

import main
import upstream
from tests.conftest import FARM_ID, PLOT_ID, ScriptedModel
from graph import build_graph
from upstream import UpstreamError


def _use(monkeypatch, replies):
    monkeypatch.setattr(main, "graph", build_graph(ScriptedModel(responses=replies), MemorySaver()))
    return TestClient(main.app)


def test_chat_returns_reply(monkeypatch, upstreams):
    client = _use(monkeypatch, [AIMessage(content="Hello, farmer.")])

    response = client.post("/v1/chat", json={"farm_id": FARM_ID, "message": "Hi"})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Hello, farmer."
    assert body["approval"] is None
    assert body["thread_id"]


def test_emitter_change_round_trip_through_approval_endpoint(monkeypatch, upstreams):
    client = _use(monkeypatch, [
        AIMessage(content="", tool_calls=[{"name": "change_emitter", "args": {"plot_id": PLOT_ID, "emitter_id": "dripnet-pc-2.0"}, "id": "t1"}]),
        AIMessage(content="Changed."),
    ])

    first = client.post("/v1/chat", json={"farm_id": FARM_ID, "message": "Switch to 2.0"}).json()
    assert first["reply"] is None
    assert first["approval"]["changes"][0]["emitter_id"] == "dripnet-pc-2.0"

    blocked = client.post("/v1/chat", json={"farm_id": FARM_ID, "thread_id": first["thread_id"], "message": "Hi?"})
    assert blocked.status_code == 409

    second = client.post(f"/v1/chat/{first['thread_id']}/approval", json={"approved": True}).json()
    assert second["reply"] == "Changed."
    assert upstreams["patch"] == [(PLOT_ID, "dripnet-pc-2.0")]


def test_approval_without_pending_change_is_404(monkeypatch, upstreams):
    client = _use(monkeypatch, [])

    response = client.post("/v1/chat/no-such-thread/approval", json={"approved": True})

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_registry_down_is_503_problem(monkeypatch, upstreams):
    client = _use(monkeypatch, [])

    def down(farm_id):
        raise UpstreamError("registry-service")

    monkeypatch.setattr(upstream, "list_farm_plots", down)

    response = client.post("/v1/chat", json={"farm_id": FARM_ID, "message": "Hi"})

    assert response.status_code == 503
    assert response.json()["code"] == "UPSTREAM_UNAVAILABLE"
    assert response.headers["content-type"] == "application/problem+json"
