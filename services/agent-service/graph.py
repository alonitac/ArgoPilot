"""The agent graph: load_farm -> agent -> (approval ->) tools -> agent ... -> reply."""

import json
from typing import Annotated, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

import upstream
from tools import TOOLS, TOOLS_BY_NAME

SYSTEM_PROMPT = """You are the assistant for one AgroPilot farm. Help the grower with irrigation.

Plots on this farm:
{plots}

Use get_plan to read a plot's irrigation plan. Use change_emitter only when the grower asks
to change a plot's emitter; the grower approves each change before it runs. Keep answers short."""


class State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    farm_id: str
    farm_plots: list[dict]
    approved: bool | None


def _route_after_agent(state: State) -> str:
    calls = state["messages"][-1].tool_calls
    if not calls:
        return END
    if any(call["name"] == "change_emitter" for call in calls):
        return "approval"
    return "tools"


def build_graph(model: BaseChatModel, checkpointer):
    bound = model.bind_tools(TOOLS)

    def load_farm(state: State) -> dict:
        return {"farm_plots": upstream.list_farm_plots(state["farm_id"])}

    def agent(state: State) -> dict:
        system = SystemMessage(SYSTEM_PROMPT.format(plots=json.dumps(state["farm_plots"], indent=2)))
        reply = bound.invoke([system, *state["messages"]])
        return {"messages": [reply], "approved": None}

    def approval(state: State) -> dict:
        calls = [c["args"] for c in state["messages"][-1].tool_calls if c["name"] == "change_emitter"]
        decision = interrupt({"question": "Approve these emitter changes?", "changes": calls})
        return {"approved": bool(decision["approved"])}

    def tools(state: State) -> dict:
        results = []
        for call in state["messages"][-1].tool_calls:
            if call["name"] == "change_emitter" and not state["approved"]:
                content = "The grower declined this change. Do not retry it."
            else:
                content = TOOLS_BY_NAME[call["name"]].invoke(call["args"])
            results.append(ToolMessage(content=content, tool_call_id=call["id"]))
        return {"messages": results}

    builder = StateGraph(State)
    builder.add_node("load_farm", load_farm)
    builder.add_node("agent", agent)
    builder.add_node("approval", approval)
    builder.add_node("tools", tools)
    builder.add_edge(START, "load_farm")
    builder.add_edge("load_farm", "agent")
    builder.add_conditional_edges("agent", _route_after_agent, ["approval", "tools", END])
    builder.add_edge("approval", "tools")
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=checkpointer)
