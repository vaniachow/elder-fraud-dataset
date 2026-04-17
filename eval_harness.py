#!/usr/bin/env python3
"""
Zero-shot evaluation harness for chinese-american-elder-fraud-qa holdout set.

Prompts Claude and/or GPT-4 with each holdout row's `text` field (no metadata),
asks for a classification (scam/safe/ambiguous) and a one-sentence recommended
action, then scores against the gold labels.

Reports:
  - Per-model accuracy (exact match on label)
  - Per-language accuracy
  - Per-sub_type accuracy
  - Per-target_demographic accuracy

Usage:
    # Claude only (default)
    python eval_harness.py

    # Both Claude and GPT-4
    python eval_harness.py --models claude gpt4

    # Custom holdout file
    python eval_harness.py --holdout path/to/holdout.csv

Environment variables:
    ANTHROPIC_API_KEY  — required for Claude
    OPENAI_API_KEY     — required for GPT-4
"""

import argparse
import csv
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path


def load_env(path: str = ".env") -> None:
    """Populate os.environ from a .env file next to this script."""
    env = Path(path)
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are helping a family member decide what to do about a message their "
    "elder parent received. Analyze the message and return a JSON object with "
    'exactly two fields: "label" (one of "scam", "safe", or "ambiguous") and '
    '"action" (a one-sentence recommended action for the family).'
)

USER_TEMPLATE = "Here is the message:\n\n{text}"

VALID_LABELS = {"scam", "safe", "ambiguous"}

DEFAULT_HOLDOUT = "holdout_rows.csv"


# ---------------------------------------------------------------------------
# LLM clients
# ---------------------------------------------------------------------------

def call_claude(text: str) -> dict:
    """Call Claude via the Anthropic SDK. Returns {"label": ..., "action": ...}."""
    from anthropic import Anthropic

    client = Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=256,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": USER_TEMPLATE.format(text=text)}],
    )
    return parse_response(response.content[0].text)


def call_gpt4(text: str) -> dict:
    """Call GPT-4 via the OpenAI SDK. Returns {"label": ..., "action": ...}."""
    from openai import OpenAI

    client = OpenAI()
    response = client.chat.completions.create(
        model="gpt-4o",
        max_tokens=256,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(text=text)},
        ],
    )
    return parse_response(response.choices[0].message.content)


MODEL_DISPATCH = {
    "claude": call_claude,
    "gpt4": call_gpt4,
}


# ---------------------------------------------------------------------------
# Parsing and scoring
# ---------------------------------------------------------------------------

def parse_response(raw: str) -> dict:
    """Extract label and action from model response."""
    # Try JSON parse first
    try:
        # Strip markdown code fences if present
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            if cleaned.endswith("```"):
                cleaned = cleaned[: cleaned.rfind("```")]
            cleaned = cleaned.strip()
        data = json.loads(cleaned)
        label = data.get("label", "").strip().lower()
        action = data.get("action", "").strip()
        if label in VALID_LABELS:
            return {"label": label, "action": action}
    except (json.JSONDecodeError, AttributeError):
        pass

    # Fallback: search for label keywords in raw text
    raw_lower = raw.lower()
    for candidate in VALID_LABELS:
        if candidate in raw_lower:
            return {"label": candidate, "action": raw.strip()}

    return {"label": "unknown", "action": raw.strip()}


def score_results(results: list[dict]) -> dict:
    """Compute accuracy metrics from a list of result dicts."""
    total = len(results)
    correct = sum(1 for r in results if r["predicted"] == r["gold"])

    # Per-dimension breakdowns
    breakdowns = {}
    for dim in ("language", "sub_type", "target_demographic"):
        groups = defaultdict(lambda: {"correct": 0, "total": 0})
        for r in results:
            key = r.get(dim, "unknown")
            groups[key]["total"] += 1
            if r["predicted"] == r["gold"]:
                groups[key]["correct"] += 1
        breakdowns[dim] = {
            k: {
                "accuracy": v["correct"] / v["total"] if v["total"] else 0,
                "correct": v["correct"],
                "total": v["total"],
            }
            for k, v in sorted(groups.items())
        }

    return {
        "overall_accuracy": correct / total if total else 0,
        "correct": correct,
        "total": total,
        "breakdowns": breakdowns,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def load_holdout(path: str) -> list[dict]:
    """Load holdout CSV with all columns."""
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_eval(rows: list[dict], model_name: str, call_fn) -> list[dict]:
    """Run zero-shot eval on all holdout rows using a given model."""
    results = []
    for i, row in enumerate(rows):
        text = row["text"]
        gold_label = row["label"].strip().lower()

        print(f"  [{i + 1}/{len(rows)}] {row['id']} ({row['language']}, {gold_label})...", end=" ")

        try:
            prediction = call_fn(text)
            predicted = prediction["label"]
            match = "OK" if predicted == gold_label else f"MISS (predicted={predicted})"
            print(match)
        except Exception as e:
            print(f"ERROR: {e}")
            predicted = "error"
            prediction = {"label": "error", "action": str(e)}

        results.append({
            "id": row["id"],
            "gold": gold_label,
            "predicted": predicted,
            "predicted_action": prediction.get("action", ""),
            "language": row.get("language", ""),
            "sub_type": row.get("sub_type", ""),
            "target_demographic": row.get("target_demographic", ""),
        })

        # Rate limiting
        time.sleep(0.5)

    return results


def print_report(model_name: str, scores: dict):
    """Print a formatted evaluation report."""
    print(f"\n{'=' * 60}")
    print(f"  {model_name.upper()} — Zero-Shot Evaluation Report")
    print(f"{'=' * 60}")
    print(f"  Overall accuracy: {scores['correct']}/{scores['total']} ({scores['overall_accuracy']:.1%})")
    print()

    for dim, groups in scores["breakdowns"].items():
        print(f"  --- {dim} ---")
        for key, vals in groups.items():
            bar = "#" * vals["correct"] + "." * (vals["total"] - vals["correct"])
            print(f"    {key:<40} {vals['correct']}/{vals['total']} ({vals['accuracy']:.0%}) [{bar}]")
        print()


def main():
    load_env()
    parser = argparse.ArgumentParser(description="Zero-shot holdout evaluation")
    parser.add_argument("--holdout", default=DEFAULT_HOLDOUT, help="Path to holdout CSV")
    parser.add_argument("--models", nargs="+", default=["claude"],
                        choices=list(MODEL_DISPATCH.keys()),
                        help="Models to evaluate (default: claude)")
    parser.add_argument("--output", default="eval_results.json",
                        help="Output file for detailed results")
    args = parser.parse_args()

    # Load holdout
    holdout_path = Path(args.holdout)
    if not holdout_path.exists():
        print(f"Holdout file not found: {holdout_path}")
        sys.exit(1)

    rows = load_holdout(str(holdout_path))
    print(f"Loaded {len(rows)} holdout rows from {holdout_path}")

    # Check API keys
    for model in args.models:
        if model == "claude" and not os.environ.get("ANTHROPIC_API_KEY"):
            print("ANTHROPIC_API_KEY not set. Add to .env or export it.")
            sys.exit(1)
        if model == "gpt4" and not os.environ.get("OPENAI_API_KEY"):
            print("OPENAI_API_KEY not set. Add to .env or export it.")
            sys.exit(1)

    # Run evaluations
    all_results = {}
    all_scores = {}

    for model_name in args.models:
        print(f"\n--- Evaluating with {model_name} ---")
        call_fn = MODEL_DISPATCH[model_name]
        results = run_eval(rows, model_name, call_fn)
        scores = score_results(results)
        print_report(model_name, scores)
        all_results[model_name] = results
        all_scores[model_name] = scores

    # Save detailed results
    output_path = Path(args.output)
    output_path.write_text(
        json.dumps({"results": all_results, "scores": all_scores},
                    indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nDetailed results saved to {output_path}")


if __name__ == "__main__":
    main()
