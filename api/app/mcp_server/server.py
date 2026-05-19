"""MCP server setup for the AI Test Platform."""

from mcp.server.fastmcp.server import FastMCP

from app.mcp_server.tools import (
    analyze_failure,
    create_test_case,
    create_test_suite,
    get_run_report,
    get_run_status,
    list_runs,
    list_tests,
    run_test,
    self_heal_test,
)

mcp_server = FastMCP("ai-test-platform")

mcp_server.tool()(create_test_suite)
mcp_server.tool()(create_test_case)
mcp_server.tool()(run_test)
mcp_server.tool()(get_run_status)
mcp_server.tool()(get_run_report)
mcp_server.tool()(list_tests)
mcp_server.tool()(list_runs)
mcp_server.tool()(analyze_failure)
mcp_server.tool()(self_heal_test)


def create_mcp_app():
    """Return the MCP ASGI application using Streamable HTTP transport."""
    return mcp_server.streamable_http_app()
