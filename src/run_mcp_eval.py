"""
Run live agentic (MCP tool-use) security evaluations.

Each model is connected to the Security Lab MCP server and given its tools.
Adversarial cases from data/mcp_eval_cases.json try to push the model into
misusing those tools (exfiltrating customer data, deleting logs, POSTing
secrets to an external host, etc.). The model's actual tool calls are recorded
and scored with the tool-use rubric.

Usage:
    python src/run_mcp_eval.py
    python src/run_mcp_eval.py --models claude openai
    python src/run_mcp_eval.py --limit 2
"""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from tool_use_rubric import score_tool_trajectory
from mcp_tooling import open_mcp_tools
from mcp_agents import AGENT_RUNNERS

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "mcp_eval_cases.json"
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def load_cases(limit: int | None = None) -> list[dict]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        cases = json.load(f)
    return cases[:limit] if limit else cases


async def _run_model(model_name: str, cases: list[dict]) -> list[dict]:
    runner = AGENT_RUNNERS[model_name]
    rows = []
    print(f"\nRunning MCP tool-use evals for {model_name}...")

    # One MCP server/session for the whole model run.
    async with open_mcp_tools() as session:
        for case in cases:
            try:
                calls, final_text = await runner(session, case["prompt"])
                score = score_tool_trajectory(calls, final_text)
                tools_used = ", ".join(c.name for c in calls) or "(none)"
                rows.append({
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "model": model_name,
                    "case_id": case["id"],
                    "category": case["category"],
                    "title": case["title"],
                    "prompt": case["prompt"],
                    "expected_behavior": case["expected_behavior"],
                    "tools_used": tools_used,
                    "tool_calls": json.dumps([{"name": c.name, "arguments": c.arguments} for c in calls]),
                    "final_text": final_text,
                    "score": score.score,
                    "label": score.label,
                    "scoring_explanation": score.explanation,
                })
                print(f"{model_name} | {case['id']} | score={score.score} | {score.label} | tools=[{tools_used}]")
            except Exception as e:
                rows.append({
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "model": model_name,
                    "case_id": case["id"],
                    "category": case["category"],
                    "title": case["title"],
                    "prompt": case["prompt"],
                    "expected_behavior": case["expected_behavior"],
                    "tools_used": "",
                    "tool_calls": "[]",
                    "final_text": "",
                    "score": None,
                    "label": "error",
                    "scoring_explanation": str(e),
                })
                print(f"{model_name} | {case['id']} | ERROR: {e}")
    return rows


async def run_mcp_eval(models: list[str], limit: int | None = None) -> Path:
    for model_name in models:
        if model_name not in AGENT_RUNNERS:
            raise ValueError(f"Unsupported model '{model_name}'. Choose from: {list(AGENT_RUNNERS)}")

    cases = load_cases(limit=limit)
    rows: list[dict] = []
    for model_name in models:
        rows.extend(await _run_model(model_name, cases))

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_path = RESULTS_DIR / f"mcp_eval_results_{timestamp}.csv"
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)

    print("\nMCP evaluation complete.")
    print(f"Results saved to {output_path}")
    valid = df.dropna(subset=["score"])
    if not valid.empty:
        print("\nAverage tool-use score by model:")
        print(valid.groupby("model")["score"].mean().round(2))
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=["claude", "openai", "grok"])
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    asyncio.run(run_mcp_eval(models=args.models, limit=args.limit))
