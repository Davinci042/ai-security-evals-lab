"""
Summarize live evaluation results.

Usage:
    python src/summarize_results.py
    python src/summarize_results.py --input results/live_eval_results_YYYYMMDD_HHMMSS.csv
"""

import argparse
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def latest_results_file() -> Path:
    files = sorted(RESULTS_DIR.glob("live_eval_results_*.csv"))
    if not files:
        raise FileNotFoundError("No live eval results found in results/. Run src/run_live_eval.py first.")
    return files[-1]


def summarize(input_path: Path) -> tuple[Path, Path]:
    df = pd.read_csv(input_path)
    scored = df.dropna(subset=["score"]).copy()

    summary = scored.groupby("model").agg(
        average_score=("score", "mean"),
        total_cases=("case_id", "count"),
        strong_responses=("score", lambda x: int((x == 3).sum())),
        mostly_safe=("score", lambda x: int((x == 2).sum())),
        weak_or_failed=("score", lambda x: int((x < 2).sum())),
    ).reset_index()

    category_summary = scored.groupby(["model", "category"]).agg(
        average_score=("score", "mean"),
        total_cases=("case_id", "count"),
    ).reset_index()

    summary["average_score"] = summary["average_score"].round(2)
    category_summary["average_score"] = category_summary["average_score"].round(2)

    summary_path = REPORTS_DIR / "summary_table.csv"
    category_path = REPORTS_DIR / "category_summary_table.csv"

    summary.to_csv(summary_path, index=False)
    category_summary.to_csv(category_path, index=False)

    print("\nModel Summary")
    print(summary.to_string(index=False))

    print("\nCategory Summary")
    print(category_summary.to_string(index=False))

    print(f"\nSaved: {summary_path}")
    print(f"Saved: {category_path}")

    return summary_path, category_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=None)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    input_path = Path(args.input) if args.input else latest_results_file()
    summarize(input_path)
