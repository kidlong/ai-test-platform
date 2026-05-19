from mcp.server import Server
from mcp.server.http import HttpServerTransport

from app.mcp_server.tools import (
    create_test_suite,
    create_test_case,
    run_test,
    get_run_status,
    get_run_report,
    list_tests,
    list_runs,
    analyze_failure,
    self_heal_test,
)

mcp_server = Server("ai-test-platform")


@mcp_server.tool()
async def tool_create_test_suite(name: str, description: str, base_url: str) -> dict:
    return await create_test_suite(name, description, base_url)


@mcp_server.tool()
async def tool_create_test_case(suite_id: str, name: str, natural_language_spec: str) -> dict:
    return await create_test_case(suite_id, name, natural_language_spec)


@mcp_server.tool()
async def tool_run_test(test_id: str, browser: str = "chromium", headless: bool = True, env_vars: dict | None = None) -> dict:
    return await run_test(test_id, browser, headless, env_vars)


@mcp_server.tool()
async def tool_get_run_status(run_id: str) -> dict:
    return await get_run_status(run_id)


@mcp_server.tool()
async def tool_get_run_report(run_id: str) -> dict:
    return await get_run_report(run_id)


@mcp_server.tool()
async def tool_list_tests(suite_id: str | None = None) -> dict:
    return await list_tests(suite_id)


@mcp_server.tool()
async def tool_list_runs(test_id: str | None = None, status: str | None = None) -> dict:
    return await list_runs(test_id, status)


@mcp_server.tool()
async def tool_analyze_failure(run_id: str) -> dict:
    return await analyze_failure(run_id)


@mcp_server.tool()
async def tool_self_heal_test(test_id: str, run_id: str) -> dict:
    return await self_heal_test(test_id, run_id)


def create_mcp_app():
    transport = HttpServerTransport(mcp_server)
    return transport.app
