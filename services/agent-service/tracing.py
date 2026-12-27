"""Langfuse tracing. One trace per chat turn, grouped into a session per thread.

Tracing is off unless LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY are set.
"""

from contextlib import contextmanager

from langfuse import Langfuse, get_client, propagate_attributes
from langfuse.langchain import CallbackHandler

from config import settings

ENABLED = bool(settings.langfuse_public_key and settings.langfuse_secret_key)

if ENABLED:
    # Explicit keys: pydantic reads .env but does not export it to os.environ, which the SDK would read.
    Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
        environment=settings.langfuse_environment,
    )


@contextmanager
def traced_turn(name: str, thread_id: str, farm_id: str | None, input):
    """Wrap one graph invocation in a root observation. Yields (graph config, set_output)."""
    config = {"configurable": {"thread_id": thread_id}}
    if not ENABLED:
        yield config, lambda output: None
        return
    langfuse = get_client()
    with langfuse.start_as_current_observation(as_type="agent", name=name, input=input) as root:
        with propagate_attributes(
            trace_name=name,
            session_id=thread_id,
            tags=["agent-service"],
            metadata={"farm_id": farm_id} if farm_id else None,
        ):
            config["callbacks"] = [CallbackHandler(public_key=settings.langfuse_public_key)]
            yield config, lambda output: root.update(output=output)


def flush() -> None:
    if ENABLED:
        get_client().flush()
