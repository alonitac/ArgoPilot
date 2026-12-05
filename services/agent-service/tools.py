"""Tools the model can call. Each returns a string, because that is what the model reads back."""

import json

from langchain_core.tools import tool

import upstream
from upstream import UpstreamError, UpstreamRejected


def _failure(exc: UpstreamError) -> str:
    if isinstance(exc, UpstreamRejected) and exc.detail:
        return f"Failed: {exc.detail}"
    return f"Failed: {exc.service} is unavailable"


@tool
def get_plan(plot_id: str, days: int = 7) -> str:
    """Read the irrigation plan for one plot. days is 1 to 7."""
    try:
        return json.dumps(upstream.get_plan(plot_id, days))
    except UpstreamError as exc:
        return _failure(exc)


@tool
def change_emitter(plot_id: str, emitter_id: str) -> str:
    """Change the drip emitter of one plot. The grower must approve this before it runs."""
    try:
        plot = upstream.set_plot_emitter(plot_id, emitter_id)
    except UpstreamError as exc:
        return _failure(exc)
    return json.dumps({"plot_id": plot.get("id"), "emitter_id": plot.get("emitter_id")})


TOOLS = [get_plan, change_emitter]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}
