"""Graph assembly with a durable Postgres checkpointer.

Checkpointing is what makes runs resumable and crash-safe, and lets any stateless
worker pod pick up any thread by thread_id.
"""
from contextlib import asynccontextmanager
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.schemas.models import AgentState
from app.graph.nodes import agent_node, tool_node
from app.core.config import get_settings


def _should_continue(state: AgentState) -> str:
    """Route to tools if the model asked for them; otherwise stop.
    Hard step cap prevents runaway loops (defense in depth with recursion_limit)."""
    if state.step_count >= get_settings().graph_recursion_limit:
        return END
    last = state.messages[-1]
    if getattr(last, "tool_calls", None):
        return "tools"
    return END


def build_graph(checkpointer):
    g = StateGraph(AgentState)
    g.add_node("agent", agent_node)
    g.add_node("tools", tool_node)
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", _should_continue, {"tools": "tools", END: END})
    g.add_edge("tools", "agent")          # loop back after tool execution
    return g.compile(checkpointer=checkpointer)


@asynccontextmanager
async def graph_session():
    """Open a checkpointer-backed graph. Used by workers per run."""
    s = get_settings()
    async with AsyncPostgresSaver.from_conn_string(s.postgres_dsn) as cp:
        await cp.setup()
        yield build_graph(cp)
