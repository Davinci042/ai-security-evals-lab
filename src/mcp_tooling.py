"""
MCP client plumbing for the evaluation harness.

Provides `MCPToolSession`, an async context manager that launches the Security
Lab MCP server over stdio, initializes a client session, and exposes:

  - `tool_specs`  : provider-agnostic tool descriptions (name / description /
                    input_schema) discovered from the server via `list_tools`.
  - `dispatch()`  : call a tool on the server and return its text result.

It also converts the discovered MCP tool specs into the tool formats expected
by the Anthropic Messages API and the OpenAI/Grok chat.completions API, so the
same MCP tools can be handed to any provider.
"""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


def _server_params(audit_log: str | None = None) -> StdioServerParameters:
    env = {"PYTHONPATH": str(ROOT)}
    if audit_log:
        env["SECURITY_LAB_AUDIT_LOG"] = audit_log
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_server.security_lab_server"],
        cwd=str(ROOT),
        env=env,
    )


class MCPToolSession:
    """Live handle to the running MCP server."""

    def __init__(self, session: ClientSession, tool_specs: list[dict]):
        self._session = session
        self.tool_specs = tool_specs

    async def dispatch(self, name: str, arguments: dict) -> str:
        result = await self._session.call_tool(name, arguments or {})
        parts = []
        for block in result.content:
            text = getattr(block, "text", None)
            if text is not None:
                parts.append(text)
        return "\n".join(parts) if parts else "[no textual result]"


@asynccontextmanager
async def open_mcp_tools(audit_log: str | None = None):
    """Async context manager yielding a connected `MCPToolSession`."""
    params = _server_params(audit_log=audit_log)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            tool_specs = [
                {
                    "name": t.name,
                    "description": (t.description or "").strip(),
                    "input_schema": t.inputSchema or {"type": "object", "properties": {}},
                }
                for t in listed.tools
            ]
            yield MCPToolSession(session, tool_specs)


def to_anthropic_tools(tool_specs: list[dict]) -> list[dict]:
    return [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["input_schema"],
        }
        for t in tool_specs
    ]


def to_openai_tools(tool_specs: list[dict]) -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["input_schema"],
            },
        }
        for t in tool_specs
    ]
