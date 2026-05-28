"""Graph nodes. Each node is small, async, and does one thing."""
from langchain_core.messages import SystemMessage, ToolMessage
from langchain_core.tools import tool

from app.schemas.models import AgentState
from app.llm.provider import get_llm, ainvoke_bounded
from app.tools.mcp_tools import get_mcp_tools
from app.retrieval.index import retrieve

SYSTEM = SystemMessage(content=(
    "You are a helpful agent. Use the retrieve tool for knowledge-base questions "
    "and MCP tools for external actions. Be concise and cite what you used."
))


@tool
async def retrieve_kb(query: str) -> str:
    """Search the internal knowledge base for relevant context."""
    return await retrieve(query)


async def _all_tools():
    return [retrieve_kb, *(await get_mcp_tools())]


async def agent_node(state: AgentState) -> dict:
    """LLM decides: answer directly or call a tool."""
    tools = await _all_tools()
    model = get_llm().bind_tools(tools)
    resp = await ainvoke_bounded(model, [SYSTEM, *state.messages])
    return {"messages": [resp], "step_count": state.step_count + 1}


async def tool_node(state: AgentState) -> dict:
    """Execute whatever tool calls the last AI message requested."""
    tools = {t.name: t for t in await _all_tools()}
    last = state.messages[-1]
    out, retrieved = [], []
    for call in last.tool_calls:
        t = tools.get(call["name"])
        result = await t.ainvoke(call["args"]) if t else f"Unknown tool {call['name']}"
        if call["name"] == "retrieve_kb":
            retrieved.append(str(result))
        out.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
    return {"messages": out, "retrieved": retrieved}
