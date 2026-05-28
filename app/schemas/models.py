"""Typed contracts: API I/O and the LangGraph state object."""
from typing import Annotated, Literal
from operator import add
from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages


# --- API ---
class RunRequest(BaseModel):
    thread_id: str = Field(..., description="Session/conversation id for checkpointing")
    message: str
    stream: bool = True


class RunAccepted(BaseModel):
    run_id: str
    thread_id: str
    status: Literal["queued"] = "queued"


class RunResult(BaseModel):
    run_id: str
    thread_id: str
    status: Literal["queued", "running", "done", "error"]
    answer: str | None = None
    steps: int = 0
    error: str | None = None


# --- Graph state ---
# Reducers (add_messages / add) make state updates concurrent-safe across nodes.
class AgentState(BaseModel):
    messages: Annotated[list, add_messages] = Field(default_factory=list)
    retrieved: Annotated[list[str], add] = Field(default_factory=list)
    step_count: int = 0
