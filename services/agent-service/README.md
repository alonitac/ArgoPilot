# agent-service

A LangGraph assistant for one farm. A grower chats with it; it reads plans from planner-service
and can change a plot's emitter in registry-service, but only after the grower approves.

## Run

```bash
cd services/agent-service
cp .env.example .env          # set AWS_REGION and AWS credentials; REGISTRY_URL and PLANNER_URL must point at running services
uv sync
uv run uvicorn main:app --host 127.0.0.1 --port 8003
```

## Graph

```mermaid
flowchart TD
    msg([Grower message]) --> load_farm["load_farm<br/>the farm's plots"]
    load_farm --> agent{{"agent<br/>LLM decides the next step"}}
    agent -- "get_plan" --> tools["tools<br/>get_plan, change_emitter"]
    tools --> agent
    agent -- "change_emitter" --> approval[/"approval<br/>pause for the grower"/]
    approval -- "yes or no" --> tools
    agent -- "final answer" --> reply([Reply to the grower])
```

- `load_farm` runs on every turn, so plot data is fresh.
- If the model asks for `change_emitter` (alone or with other tools in the same step), the graph pauses at `approval`.
  A declined change returns a tool result saying so; the model does not retry it.

## Endpoints

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/v1/chat` | `{farm_id, thread_id?, message}` | `{thread_id, reply, approval}` |
| POST | `/v1/chat/{thread_id}/approval` | `{approved}` | `{thread_id, reply, approval}` |

`approval` is `null` unless the graph is paused; when it is set, `reply` is `null` and
`approval` holds `{question, changes}`. Sending a message while an approval is pending returns `409`.
Unknown thread for an approval returns `404`. Upstream failures return `503` with `code: UPSTREAM_UNAVAILABLE`.

## Known limits

- Conversation state lives in memory (`MemorySaver`). Restarting the service ends all threads.
- Single process only; run one uvicorn worker.
- The LLM is Claude on Amazon Bedrock (`ChatBedrockConverse`). The default model ID is `anthropic.claude-opus-5-5`; override with `AGENT_MODEL`. The ID must be enabled in your AWS account and region.

## Test

```bash
uv run pytest
```

Tests use a scripted fake model and fake upstream calls. No AWS credentials or running services are needed.
