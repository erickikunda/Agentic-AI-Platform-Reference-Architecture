"""Connect to remote MCP servers (streamable HTTP) and expose their tools to the agent.

MCP servers are independent networked services — one bounded context each — so they
deploy and scale separately from the orchestrator. Tools are loaded once at startup.
"""
from langchain_mcp_adapters.client import MultiServerMCPClient
from app.core.config import get_settings

_client: MultiServerMCPClient | None = None
_tools_cache: list | None = None


def _build_client() -> MultiServerMCPClient:
    s = get_settings()
    return MultiServerMCPClient(
        {
            # Add more servers here; each is its own domain/bounded context.
            "search": {
                "transport": "streamable_http",   # prefer HTTP over stdio for cloud
                "url": s.mcp_search_url,
            },
        }
    )


async def get_mcp_tools() -> list:
    """Return LangChain-compatible tools backed by remote MCP servers."""
    global _client, _tools_cache
    if _tools_cache is None:
        _client = _build_client()
        _tools_cache = await _client.get_tools()
    return _tools_cache
