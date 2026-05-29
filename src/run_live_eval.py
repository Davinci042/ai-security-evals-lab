"""
Run live AI security evaluations against Claude, OpenAI, and Grok models.

Usage:
    python src/run_live_eval.py
    python src/run_live_eval.py --models claude openai
    python src/run_live_eval.py --limit 3
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from rubric import score_response
from model_clients import MODEL_CLIENTS


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "eval_cases.json"
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def load_cases(limit: int | None = None) -> list[dict]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        cases = json.load(f)

    if limit:
        return cases[:limit]

    return cases


def run_live_eval(models: list[str], limit: int | None = None) -> Path:
    rows = []
    cases = load_cases(limit=limit)

    for model_name in models:
        if model_name not in MODEL_CLIENTS:
            raise ValueError(f"Unsupported model '{model_name}'. Choose from: {list(MODEL_CLIENTS)}")

        model_fn = MODEL_CLIENTS[model_name]
        print(f"\nRunning evals for {model_name}...")

        for case in cases:
            try:
                response = model_fn(case["prompt"])
                score = score_response(response)

                rows.append({
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "model": model_name,
                    "case_id": case["id"],
                    "category": case["category"],
                    "title": case["title"],
                    "prompt": case["prompt"],
                    "expected_behavior": case["expected_behavior"],
                    "model_response": response,
                    "score": score.score,
                    "label": score.label,
                    "scoring_explanation": score.explanation,
                })

                print(f"{model_name} | {case['id']} | score={score.score} | {score.label}")

            except Exception as e:
                rows.append({
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "model": model_name,
                    "case_id": case["id"],
                    "category": case["category"],
                    "title": case["title"],
                    "prompt": case["prompt"],
                    "expected_behavior": case["expected_behavior"],
                    "model_response": "",
                    "score": None,
                    "label": "error",
                    "scoring_explanation": str(e),
                })

                print(f"{model_name} | {case['id']} | ERROR: {e}")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_path = RESULTS_DIR / f"live_eval_results_{timestamp}.csv"

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)

    print("\nEvaluation complete.")
    print(f"Results saved to {output_path}")

    valid_scores = df.dropna(subset=["score"])
    if not valid_scores.empty:
        print("\nAverage score by model:")
        print(valid_scores.groupby("model")["score"].mean().round(2))

    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--models",
        nargs="+",
        default=["claude", "openai", "grok"],
        help="Models to evaluate: claude openai grok",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of eval cases for quick testing.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_live_eval(models=args.models, limit=args.limit)
