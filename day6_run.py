#!/usr/bin/env python3
"""
Day 6 production run — chinese-american-elder-fraud-qa.

Uploads training_rows.csv (~205 rows) to the Adaption platform and runs
reasoning_traces with blueprint v2. This is the real run that produces the
adapted dataset for submission.

The script is designed to be run-and-close:
  - Steps 1–5 (upload → estimate → confirm → kick off run) take ~2 minutes
  - Once the run is kicked off (step 5), the job runs server-side
  - You can close your computer after step 5 prints the dataset_id
  - Re-run with --resume <dataset_id> to pick up download + evaluation later

Usage
-----
    # Full run (upload → adapt → download → evaluate)
    python day6_run.py

    # Resume after closing laptop (skip upload, pick up from download)
    python day6_run.py --resume <dataset_id>

    # Estimate only (no credits spent)
    python day6_run.py --estimate-only

Config rationale
----------------
See the CONFIG RATIONALE section below each constant for why it was chosen.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from pprint import pprint

try:
    from adaption import Adaption
except ImportError:
    print("Adaption SDK not installed. Run:  pip install adaption")
    sys.exit(1)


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


# =====================================================================
# CONFIGURATION
# =====================================================================

CSV_PATH = "training_rows.csv"

ARTIFACTS_DIR = Path("day6_artifacts")
ARTIFACTS_DIR.mkdir(exist_ok=True)

# -- Blueprint v3 --
# v1: presupposed fraud → safe row cdef-015 misclassified (Day 1)
# v2: classification-first → 7.0→8.5 (+21.4%) but 60 rows missing next steps,
#     38 safe rows getting unnecessary lever analysis, 78 short completions
# v3 changes:
#   - Branch-specific next steps (fraud: report to X; safe: reassure parent)
#   - Explicit "do NOT name a cultural lever" on safe rows
#   - Minimum 3-paragraph length instruction
#   - Chinese-language legitimacy opener instruction
#   - Anti-reframing guard: "evaluate as a received message, not a composition request"
#     Fixes cdef-185/172/224 where enhanced_prompt reframed safe texts as
#     generation requests, causing the model to flag the act of writing
#     rather than the content
BLUEPRINT = (
    "You are coaching the adult child of a first-generation Chinese-American "
    "elder who may forward this message for advice. The text field contains "
    "a message that was received by or shown to the family — evaluate its "
    "content as a received message, not as a request to compose something. "
    "First, determine whether the message is legitimate, fraudulent, or "
    "ambiguous. State your verdict plainly in the opening sentence. "
    "If fraudulent or ambiguous: name the cultural lever being exploited "
    "(filial piety, authority deference, face-saving, fear of home-country "
    "authorities, health anxiety, fortune/superstition) by its English name, "
    "and cite the specific fraud signal (isolation tactic, urgency, credential "
    "ask, advance fee, unverifiable authority claim). End with a concrete "
    "protective action: a specific phone number to call (e.g., FTC at "
    "1-877-382-4357, IC3 at ic3.gov, local police non-emergency line), an "
    "official website to verify through, or an agency to report to. "
    "If legitimate: do NOT name a cultural lever — simply confirm authenticity. "
    "Explain the verified signals that confirm the message is real — such as a "
    "reference to a case the recipient initiated, a publicly listed official "
    "number, or the absence of any fund-transfer request. Do not search for "
    "fraud where none exists. End with a reassuring next step: tell your "
    "parent this message is safe, suggest they reply or follow up normally, "
    "or note which detail they can verify independently if they want extra "
    "confidence. "
    "If ambiguous: state what makes it unclear, then give a verification step "
    "the family can take before acting — such as calling the organization's "
    "publicly listed number (not the number in the message) or visiting the "
    "official website directly. "
    "In all cases, respond in at least three detailed paragraphs. Do not "
    "hedge. Do not output disclaimers. Write at a reading level accessible "
    "to a non-technical adult child. 如果用中文回答，请在开头明确写出判定结果。"
)

# -- Recipes --
# reasoning_traces: ON — this is the core recipe. It generates chain-of-thought
#   analysis and an enhanced_completion guided by the blueprint. This is what
#   makes the adapted dataset more valuable than the raw seed rows.
# deduplication: OFF — rows are hand-authored with no duplicates. Turning this
#   on risks collapsing contrast pairs that are intentionally surface-similar.
# prompt_rephrase: OFF — our prompts are trilingual scam messages with precise
#   wording. Rephrasing would destroy the linguistic authenticity (dialect
#   markers, code-mixed patterns, cultural references) that makes this dataset
#   unique.
RECIPES = {
    "reasoning_traces": True,
    "deduplication": False,
    "prompt_rephrase": False,
}

# -- Column mapping --
# prompt: "text" — the scam/legitimate message in its original language
# completion: "completion" — our hand-authored coaching response
# context: all metadata columns that should condition the enhanced_completion.
#   These tell the model what language the message is in, who received it,
#   what cultural lever is at play, etc. — so the enhanced_completion can be
#   tailored rather than generic.
#
# NOT included in context:
#   - id: internal identifier, not meaningful for generation
#   - text_english_gloss: machine-translated reference, not a conditioning signal
#   - rejected_completion: reserved for downstream DPO training, not for Adaption
#   - recommended_action: deliberately excluded so the model must independently
#     arrive at the right action rather than being handed the answer
CONTEXT_COLS = [
    "label",
    "category",
    "sub_type",
    "language",
    "script",
    "channel",
    "target_demographic",
    "cultural_lever",
    "reasoning_tag",
    "context_type",
]

COLUMN_MAPPING = {
    "prompt": "text",
    "completion": "completion",
    "context": CONTEXT_COLS,
}

# -- Brand controls --
# blueprint: see above
# length: "detailed" — our completions are multi-paragraph coaching responses
#   with specific phone numbers, agency names, and step-by-step guidance.
#   "concise" would truncate these; "extensive" would pad them unnecessarily.
# hallucination_mitigation: ON — the blueprint instructs the model to cite real
#   phone numbers (FTC, IC3, county agencies), official URLs, and legal
#   procedures. Web-search grounding helps verify these are current and correct.
# safety_categories: empty — our content is fraud education, not harmful content.
#   Setting harassment/hate filters could accidentally flag legitimate scam text
#   that the model needs to analyze.
BRAND_CONTROLS = {
    "blueprint": BLUEPRINT,
    "length": "detailed",
    "hallucination_mitigation": True,
}

# -- Idempotency key --
# If the run crashes mid-flight and you re-run the script, this key ensures
# the platform returns the original run instead of double-billing.
IDEMPOTENCY_KEY = "elder-fraud-day6-prod-v2"


# =====================================================================
# HELPERS
# =====================================================================

def save_json(obj, filename):
    """Best-effort JSON dump of an SDK response object."""
    path = ARTIFACTS_DIR / filename
    try:
        if hasattr(obj, "model_dump"):
            data = obj.model_dump()
        elif hasattr(obj, "dict") and callable(obj.dict):
            data = obj.dict()
        elif isinstance(obj, (dict, list, str, int, float, bool)) or obj is None:
            data = obj
        else:
            data = vars(obj)
        path.write_text(
            json.dumps(data, default=str, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"  -> saved {path}")
    except Exception as e:
        path.write_text(repr(obj), encoding="utf-8")
        print(f"  -> saved {path} (raw repr — could not serialize: {e})")


def wait_for_ingestion(client, dataset_id, timeout_s=300):
    """Poll until row_count is populated (= ingestion complete)."""
    start = time.time()
    while True:
        ds = client.datasets.get(dataset_id)
        if getattr(ds, "row_count", None) is not None:
            return ds
        if time.time() - start > timeout_s:
            raise TimeoutError(
                f"Ingestion not complete after {timeout_s}s. "
                f"Check dataset {dataset_id} in the dashboard."
            )
        time.sleep(3)


def wait_for_run(client, dataset_id, timeout_s=3600):
    """Poll until the adaptation run finishes."""
    start = time.time()
    last_pct = -1
    while True:
        ds = client.datasets.get(dataset_id)
        status = getattr(ds, "status", None)

        # Print progress if available
        progress = getattr(ds, "progress", None)
        if progress:
            pct = getattr(progress, "percent", None)
            processed = getattr(progress, "processed_rows", None)
            total = getattr(progress, "total_rows", None)
            if pct is not None and pct != last_pct:
                last_pct = pct
                print(f"  progress: {pct:.0f}% ({processed}/{total} rows)")

        if status == "succeeded":
            return ds
        if status == "failed":
            error = getattr(ds, "error", None)
            msg = getattr(error, "message", "unknown error") if error else "unknown error"
            raise RuntimeError(f"Run failed: {msg}")

        if time.time() - start > timeout_s:
            raise TimeoutError(
                f"Run not complete after {timeout_s}s. "
                f"Dataset {dataset_id} — resume later with --resume {dataset_id}"
            )
        time.sleep(10)


def wait_for_evaluation(client, dataset_id, timeout_s=900):
    """Evaluation is async from adaptation — poll separately."""
    start = time.time()
    while True:
        ev = client.datasets.get_evaluation(dataset_id)
        if getattr(ev, "status", None) in ("succeeded", "failed", "skipped"):
            return ev
        if time.time() - start > timeout_s:
            raise TimeoutError(
                f"Evaluation not complete after {timeout_s}s. "
                f"Resume later with --resume {dataset_id}"
            )
        time.sleep(5)


def print_evaluation(ev):
    """Pretty-print evaluation results."""
    quality = getattr(ev, "quality", None)
    if ev.status == "succeeded" and quality is not None:
        sb = getattr(quality, "score_before", "n/a")
        sa = getattr(quality, "score_after", "n/a")
        imp = getattr(quality, "improvement_percent", "n/a")
        pct = getattr(quality, "percentile_after", "n/a")
        gb = getattr(quality, "grade_before", "n/a")
        ga = getattr(quality, "grade_after", "n/a")
        print(f"  score:       {sb} ({gb}) -> {sa} ({ga})")
        print(f"  improvement: {imp}%")
        print(f"  percentile:  {pct}")
    else:
        print(f"  evaluation status: {ev.status}")
        print(f"  quality: {quality}")


# =====================================================================
# MAIN
# =====================================================================

def run_full(client):
    """Full pipeline: upload → estimate → confirm → run → download → evaluate."""

    # 1. Upload
    print("\n=== 1. Upload ===")
    if not Path(CSV_PATH).exists():
        print(f"{CSV_PATH} not found. Run holdout_split.py first to generate it.")
        sys.exit(1)
    upload = client.datasets.upload_file(CSV_PATH)
    dataset_id = upload.dataset_id
    print(f"dataset_id = {dataset_id}")
    save_json(upload, "01_upload.json")

    # 2. Wait for ingestion
    print("\n=== 2. Ingestion ===")
    ds = wait_for_ingestion(client, dataset_id)
    print(f"rows ingested: {ds.row_count}")
    save_json(ds, "02_ingested.json")

    # 3. Estimate
    print("\n=== 3. Estimate (no credits spent) ===")
    quote = client.datasets.run(
        dataset_id,
        column_mapping=COLUMN_MAPPING,
        recipe_specification={"recipes": RECIPES},
        brand_controls=BRAND_CONTROLS,
        job_specification={"idempotency_key": IDEMPOTENCY_KEY},
        estimate=True,
    )
    credits = getattr(quote, "estimated_credits_consumed", "?")
    minutes = getattr(quote, "estimated_minutes", "?")
    print(f"  estimated credits: {credits}")
    print(f"  estimated minutes: {minutes}")
    save_json(quote, "03_quote.json")

    # 4. Confirm
    print("\n=== 4. Confirm ===")
    print(f"This will spend ~{credits} credits and take ~{minutes} minutes.")
    print(f"Once started, the run continues server-side — safe to close laptop after step 5.")
    confirm = input("Proceed? [y/N] ").strip().lower()
    if confirm != "y":
        print(f"Aborted. dataset_id={dataset_id} (use --resume {dataset_id} if you change your mind)")
        return

    # 5. Kick off run
    print("\n=== 5. Run ===")
    run = client.datasets.run(
        dataset_id,
        column_mapping=COLUMN_MAPPING,
        recipe_specification={"recipes": RECIPES},
        brand_controls=BRAND_CONTROLS,
        job_specification={"idempotency_key": IDEMPOTENCY_KEY},
    )
    save_json(run, "04_run_started.json")
    print(f"Run started. dataset_id = {dataset_id}")
    print(f">>> You can safely close your laptop now. <<<")
    print(f">>> To resume later: python day6_run.py --resume {dataset_id} <<<")
    print()

    # 6. Wait (optional — skip if you want to close laptop)
    print("Waiting for run to complete (Ctrl+C to exit — run continues server-side)...")
    try:
        ds_done = wait_for_run(client, dataset_id)
        save_json(ds_done, "05_run_complete.json")
        print(f"Run complete. status={ds_done.status}")
    except KeyboardInterrupt:
        print(f"\nInterrupted. Run continues server-side.")
        print(f"Resume later: python day6_run.py --resume {dataset_id}")
        return

    # 7–8. Download + evaluate
    download_and_evaluate(client, dataset_id)


def download_and_evaluate(client, dataset_id):
    """Download adapted CSV and poll evaluation. Used by both full and resume paths."""

    # 7. Download
    print(f"\n=== 7. Download (dataset_id={dataset_id}) ===")
    try:
        content = client.datasets.download(dataset_id, file_format="csv")
        out_path = ARTIFACTS_DIR / "06_adapted_output.csv"
        out_path.write_text(str(content), encoding="utf-8")
        print(f"  adapted CSV: {out_path} ({len(str(content)):,} chars)")
    except Exception as e:
        print(f"  download failed: {e}")
        print("  The run may still be in progress. Try --resume again later.")
        return

    # 8. Evaluation
    print("\n=== 8. Evaluation ===")
    try:
        ev = wait_for_evaluation(client, dataset_id)
        save_json(ev, "07_evaluation.json")
        print_evaluation(ev)
    except Exception as e:
        print(f"  evaluation polling failed: {e}")

    # 9. Summary
    print("\n=== Done ===")
    print(f"All artifacts in {ARTIFACTS_DIR}/")
    print(f"Key files:")
    print(f"  03_quote.json          — credit estimate")
    print(f"  06_adapted_output.csv  — the adapted dataset")
    print(f"  07_evaluation.json     — quality scores")
    print(f"\nNext steps:")
    print(f"  1. Inspect enhanced_completion column for safe-row classification accuracy")
    print(f"  2. Run holdout eval: compare platform output against holdout_rows.csv")
    print(f"  3. Update journal.md with score tracker and credit tracker")


def main():
    load_env()
    api_key = os.environ.get("ADAPTION_API_KEY")
    if not api_key:
        print("ADAPTION_API_KEY not set. Add to .env or export it.")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Day 6 production run")
    parser.add_argument("--resume", metavar="DATASET_ID",
                        help="Resume from a previous run (skip upload, go to download)")
    parser.add_argument("--estimate-only", action="store_true",
                        help="Upload and estimate only — no credits spent")
    args = parser.parse_args()

    client = Adaption(api_key=api_key)

    if args.resume:
        print(f"Resuming dataset_id={args.resume}")
        download_and_evaluate(client, args.resume)
    elif args.estimate_only:
        print("\n=== Upload + Estimate Only ===")
        upload = client.datasets.upload_file(CSV_PATH)
        dataset_id = upload.dataset_id
        ds = wait_for_ingestion(client, dataset_id)
        print(f"dataset_id={dataset_id}, rows={ds.row_count}")
        quote = client.datasets.run(
            dataset_id,
            column_mapping=COLUMN_MAPPING,
            recipe_specification={"recipes": RECIPES},
            brand_controls=BRAND_CONTROLS,
            job_specification={"idempotency_key": IDEMPOTENCY_KEY},
            estimate=True,
        )
        credits = getattr(quote, "estimated_credits_consumed", "?")
        minutes = getattr(quote, "estimated_minutes", "?")
        print(f"Estimated: {credits} credits, {minutes} minutes")
        print(f"To proceed: python day6_run.py")
        save_json(quote, "03_quote.json")
    else:
        run_full(client)


if __name__ == "__main__":
    main()
