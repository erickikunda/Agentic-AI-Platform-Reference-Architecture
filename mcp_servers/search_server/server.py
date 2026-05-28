"""Example MCP server — one bounded context (search).

Runs as an independent networked service over streamable HTTP so it can be deployed,
versioned, and scaled separately from the orchestrator. Add auth at this boundary
(bearer token / OAuth) and validate every tool input.
"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("search", host="0.0.0.0", port=9000)


@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web and return brief results. (Stub — wire to a real provider.)"""
    # In production: call your search API, sanitize output, enforce rate limits.
    if not query.strip():
        return "empty query"
    return f"[stub] top {max_results} results for: {query}"


@mcp.tool()
def fetch_url(url: str) -> str:
    """Fetch and summarize a URL. (Stub.)"""
    if not url.startswith("https://"):
        return "only https URLs allowed"
    return f"[stub] content summary for {url}"


if __name__ == "__main__":
    # streamable-http transport for remote/cloud use
    mcp.run(transport="streamable-http")
