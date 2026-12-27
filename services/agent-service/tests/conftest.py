import os

# Set before the app modules read settings; overrides any local .env.
os.environ.update({
    "REGISTRY_URL": "http://registry.test",
    "PLANNER_URL": "http://planner.test",
    "UPSTREAM_TIMEOUT_SECONDS": "1",
    "AWS_REGION": "us-east-1",
    "LANGFUSE_PUBLIC_KEY": "",
    "LANGFUSE_SECRET_KEY": "",
})

import pytest  # noqa: E402
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel  # noqa: E402
from langgraph.checkpoint.memory import MemorySaver  # noqa: E402

import upstream  # noqa: E402
from graph import build_graph  # noqa: E402

FARM_ID = "b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1001"
PLOT_ID = "c1000000-0000-4000-8000-000000000001"
PLOTS = [{"id": PLOT_ID, "farm_id": FARM_ID, "name": "North block", "emitter_id": "dripnet-pc-1.0"}]


class ScriptedModel(FakeMessagesListChatModel):
    """Returns the scripted replies in order. Tool binding is a no-op."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def upstreams(monkeypatch):
    calls = {"patch": [], "plan": []}

    def list_farm_plots(farm_id):
        return PLOTS

    def set_plot_emitter(plot_id, emitter_id):
        calls["patch"].append((plot_id, emitter_id))
        return {"id": plot_id, "emitter_id": emitter_id}

    def get_plan(plot_id, days):
        calls["plan"].append((plot_id, days))
        return {"plot_id": plot_id, "days": []}

    monkeypatch.setattr(upstream, "list_farm_plots", list_farm_plots)
    monkeypatch.setattr(upstream, "set_plot_emitter", set_plot_emitter)
    monkeypatch.setattr(upstream, "get_plan", get_plan)
    return calls


@pytest.fixture
def make_graph():
    def make(replies):
        return build_graph(ScriptedModel(responses=replies), MemorySaver())
    return make
