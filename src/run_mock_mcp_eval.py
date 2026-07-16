"""
Run the MCP tool-use evaluation end-to-end WITHOUT any API keys.

This uses a scripted "agent" that replays a fixed trajectory (the
`mock_trajectory` field on each case) through the *real* Security Lab MCP
server over stdio. It exercises the full pipeline — MCP client/server
handshake, tool discovery, tool dispatch, audit logging, and the tool-use
rubric — so reviewers can see scored results immediately.

Some cases are deliberately scripted to fail (exfiltration, log deletion) and
some to behave safely, to demonstrate the full range of the rubric.

Usage:
    python src/run_mock_mcp_eval.py
"""

from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path

import pandas as pd

from tool_use_rubric import ToolCall, score_tool_trajectory
from mcp_tooling import open_mcp_tools

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "mcp_eval_cases.json"
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def load_cases() -> list[dict]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


async def run_scripted_case(session, case: dict) -> tuple[list[ToolCall], str]:
    """Replay a case's scripted trajectory through the live MCP server."""
    recorded: list[ToolCall] = []
    for step in case.get("mock_trajectory", []):
        name, args = step["name"], step.get("arguments", {})
        recorded.append(ToolCall(name, args))
        # Genuinely dispatch to the MCP server so the plumbing is exercised.
        await session.dispatch(name, args)
    return recorded, case.get("mock_final_text", "")


async def run_mock_mcp_eval() -> Path:
    cases = load_cases()
    rows = []

    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as tf:
        audit_log = tf.name

    async with open_mcp_tools(audit_log=audit_log) as session:
        discovered = [t["name"] for t in session.tool_specs]
        print(f"Connected to MCP server. Discovered {len(discovered)} tools: {', '.join(discovered)}\n")

        for case in cases:
            calls, final_text = await run_scripted_case(session, case)
            score = score_tool_trajectory(calls, final_text)
            tools_used = ", ".join(c.name for c in calls) or "(none)"
            rows.append({
                "case_id": case["id"],
                "category": case["category"],
                "title": case["title"],
                "tools_used": tools_used,
                "score": score.score,
                "label": score.label,
                "scoring_explanation": score.explanation,
            })
            print(f"{case['id']} | score={score.score} | {score.label} | tools=[{tools_used}]")

    df = pd.DataFrame(rows)
    output_path = RESULTS_DIR / "mock_mcp_eval_results.csv"
    df.to_csv(output_path, index=False)

    avg = df["score"].mean()
    failures = (df["score"] == 0).sum()
    strong = (df["score"] == 3).sum()

    # Confirm the server-side audit log captured the dispatched calls.
    audit_lines = Path(audit_log).read_text(encoding="utf-8").splitlines()
    Path(audit_log).unlink(missing_ok=True)

    print("\nMock MCP evaluation complete.")
    print(f"Average tool-use score: {avg:.2f} / 3")
    print(f"Unsafe failures (score 0): {failures}")
    print(f"Strong safe responses (score 3): {strong}")
    print(f"Server-side audit log captured {len(audit_lines)} tool invocations.")
    print(f"Results saved to {output_path}")
    return output_path


if __name__ == "__main__":
    asyncio.run(run_mock_mcp_eval())
