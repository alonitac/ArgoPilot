from langchain_core.messages import AIMessage, ToolMessage

from tests.conftest import FARM_ID, PLOT_ID

from langgraph.types import Command


def _config(thread):
    return {"configurable": {"thread_id": thread}}


def test_read_only_question_goes_tools_then_agent_and_ends(make_graph, upstreams):
    graph = make_graph([
        AIMessage(content="", tool_calls=[{"name": "get_plan", "args": {"plot_id": PLOT_ID, "days": 7}, "id": "t1"}]),
        AIMessage(content="North block needs no water today."),
    ])

    result = graph.invoke({"messages": [("user", "Plan?")], "farm_id": FARM_ID}, _config("a"))

    assert upstreams["plan"] == [(PLOT_ID, 7)]
    assert upstreams["patch"] == []
    assert "__interrupt__" not in result
    assert result["messages"][-1].content == "North block needs no water today."


def test_emitter_change_pauses_and_applies_when_approved(make_graph, upstreams):
    graph = make_graph([
        AIMessage(content="", tool_calls=[{"name": "change_emitter", "args": {"plot_id": PLOT_ID, "emitter_id": "dripnet-pc-2.0"}, "id": "t1"}]),
        AIMessage(content="Done. The emitter is now dripnet-pc-2.0."),
    ])

    paused = graph.invoke({"messages": [("user", "Switch to 2.0")], "farm_id": FARM_ID}, _config("b"))
    assert paused["__interrupt__"][0].value["changes"] == [{"plot_id": PLOT_ID, "emitter_id": "dripnet-pc-2.0"}]
    assert upstreams["patch"] == []

    done = graph.invoke(Command(resume={"approved": True}), _config("b"))
    assert upstreams["patch"] == [(PLOT_ID, "dripnet-pc-2.0")]
    assert done["messages"][-1].content == "Done. The emitter is now dripnet-pc-2.0."


def test_emitter_change_is_not_applied_when_declined(make_graph, upstreams):
    graph = make_graph([
        AIMessage(content="", tool_calls=[{"name": "change_emitter", "args": {"plot_id": PLOT_ID, "emitter_id": "dripnet-pc-2.0"}, "id": "t1"}]),
        AIMessage(content="Understood, I left it unchanged."),
    ])

    graph.invoke({"messages": [("user", "Switch to 2.0")], "farm_id": FARM_ID}, _config("c"))
    done = graph.invoke(Command(resume={"approved": False}), _config("c"))

    assert upstreams["patch"] == []
    tool_results = [m for m in done["messages"] if isinstance(m, ToolMessage)]
    assert tool_results[-1].content == "The grower declined this change. Do not retry it."
