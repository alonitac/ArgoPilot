import uuid
from contextlib import asynccontextmanager
from http import HTTPStatus

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from langchain_aws import ChatBedrockConverse
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from pydantic import BaseModel, Field

from config import settings
from graph import build_graph
from tracing import flush as flush_traces, traced_turn
from upstream import UpstreamError


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    flush_traces()


app = FastAPI(title="AgroPilot agent-service", version="0.1.0", lifespan=lifespan)


class ApiError(Exception):
    def __init__(self, status: int, code: str, detail: str):
        self.status = status
        self.code = code
        self.detail = detail


def problem(status: int, code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        content={
            "type": "about:blank",
            "title": HTTPStatus(status).phrase,
            "status": status,
            "detail": detail,
            "code": code,
        },
    )


@app.exception_handler(ApiError)
async def api_error_handler(request, exc: ApiError):
    return problem(exc.status, exc.code, exc.detail)


@app.exception_handler(UpstreamError)
async def upstream_error_handler(request, exc: UpstreamError):
    return problem(503, "UPSTREAM_UNAVAILABLE", f"{exc.service} is unavailable")


@app.exception_handler(RequestValidationError)
async def request_validation_handler(request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = ".".join(str(part) for part in first["loc"][1:])
    detail = f"{field}: {first['msg']}" if field else first["msg"]
    return problem(422, "VALIDATION", detail)


graph = build_graph(
    ChatBedrockConverse(
        model_id=settings.agent_model,
        region_name=settings.aws_region,
        credentials_profile_name=settings.aws_profile,
        max_tokens=4096,
    ),
    MemorySaver(),
)


class ChatBody(BaseModel):
    farm_id: str
    thread_id: str | None = None
    message: str = Field(min_length=1)


class ApprovalBody(BaseModel):
    approved: bool


class ApprovalOut(BaseModel):
    question: str
    changes: list[dict]


class ChatOut(BaseModel):
    thread_id: str
    reply: str | None
    approval: ApprovalOut | None


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _text(message: AIMessage) -> str:
    if isinstance(message.content, str):
        return message.content
    return "".join(
        block.get("text", "") for block in message.content
        if isinstance(block, dict) and block.get("type") == "text"
    )


def _turn_out(thread_id: str, result: dict) -> ChatOut:
    if result.get("__interrupt__"):
        return ChatOut(thread_id=thread_id, reply=None,
                       approval=ApprovalOut(**result["__interrupt__"][0].value))
    return ChatOut(thread_id=thread_id, reply=_text(result["messages"][-1]), approval=None)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/chat", response_model=ChatOut)
def chat(body: ChatBody):
    thread_id = body.thread_id or str(uuid.uuid4())
    if body.thread_id and graph.get_state(_config(thread_id)).next:
        raise ApiError(409, "CONFLICT", "Answer the pending approval first")
    with traced_turn("chat-turn", thread_id, body.farm_id, body.message) as (config, set_output):
        result = graph.invoke(
            {"messages": [HumanMessage(content=body.message)], "farm_id": body.farm_id},
            config,
        )
        out = _turn_out(thread_id, result)
        set_output(out.reply if out.reply is not None else out.approval.model_dump())
    return out


@app.post("/v1/chat/{thread_id}/approval", response_model=ChatOut)
def approval(thread_id: str, body: ApprovalBody):
    if not graph.get_state(_config(thread_id)).next:
        raise ApiError(404, "NOT_FOUND", "No pending approval for this thread")
    with traced_turn("approval-turn", thread_id, None, {"approved": body.approved}) as (config, set_output):
        result = graph.invoke(Command(resume={"approved": body.approved}), config)
        out = _turn_out(thread_id, result)
        set_output(out.reply if out.reply is not None else out.approval.model_dump())
    return out
