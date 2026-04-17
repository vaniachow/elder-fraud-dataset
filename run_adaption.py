#!/usr/bin/env python3
"""
Adaption platform run script — chinese-american-elder-fraud-qa.

Uploads training_rows.csv to the Adaption platform, runs reasoning_traces
with the current blueprint, and saves all artifacts to a numbered run
directory (runs/run_001/, runs/run_002/, etc.).

The script is designed to be run-and-close:
  - Steps 1–5 (upload → estimate → confirm → kick off run) take ~2 minutes
  - Once the run is kicked off (step 5), the job runs server-side
  - You can close your computer after step 5 prints the dataset_id
  - Re-run with --resume <dataset_id> to pick up download + evaluation later

Usage
-----
    # Full run (upload → adapt → download → evaluate)
    python run_adaption.py

    # Resume after closing laptop (skip upload, pick up from download)
    python run_adaption.py --resume <dataset_id>

    # Resume into a specific run directory
    python run_adaption.py --resume <dataset_id> --run-dir runs/run_002

    # Estimate only (no credits spent)
    python run_adaption.py --estimate-only

Config rationale
----------------
See the CONFIG RATIONALE comments below each constant.
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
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
# RUN DIRECTORY MANAGEMENT
# =====================================================================

RUNS_DIR = Path("runs")


def next_run_dir() -> Path:
    """Create and return the next numbered run directory (runs/run_001, etc.)."""
    RUNS_DIR.mkdir(exist_ok=True)
    existing = sorted(RUNS_DIR.glob("run_*"))
    if existing:
        last_num = max(int(d.name.split("_")[1]) for d in existing if d.name.split("_")[1].isdigit())
        next_num = last_num + 1
    else:
        next_num = 1
    run_dir = RUNS_DIR / f"run_{next_num:03d}"
    run_dir.mkdir()
    return run_dir


# =====================================================================
# CONFIGURATION
# =====================================================================

CSV_PATH = "training_rows.csv"

# -- Blueprint v3 --
# v1: presupposed fraud → safe row cdef-015 misclassified (run_001)
# v2: classification-first → 7.0→8.5 (+21.4%) but 60 rows missing next steps,
#     38 safe rows getting unnecessary lever analysis, 78 short completions
# v3 changes:
#   - Anti-reframing guard: "evaluate as a received message, not a composition request"
#     Fixes cdef-185/172/224 where enhanced_prompt reframed safe texts as
#     generation requests, causing the model to flag the act of writing
#     rather than the content
#   - Branch-specific next steps (fraud: report to X; safe: reassure parent)
#   - Explicit "do NOT name a cultural lever" on safe rows
#   - Minimum 3-paragraph length instruction
#   - Chinese-language legitimacy opener instruction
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
# reasoning_traces: ON — core recipe; generates chain-of-thought + enhanced_completion
# deduplication: OFF — hand-authored rows, no duplicates; would collapse contrast pairs
# prompt_rephrase: OFF — trilingual messages with precise wording; would destroy authenticity
RECIPES = {
    "reasoning_traces": True,
    "deduplication": False,
    "prompt_rephrase": False,
}

# -- Column mapping --
# prompt: "text" — the scam/legitimate message in its original language
# completion: "completion" — hand-authored coaching response
# context: metadata columns that condition the enhanced_completion
#
# NOT in context:
#   - id: internal identifier
#   - text_english_gloss: machine-translated reference, not a conditioning signal
#   - rejected_completion: reserved for downstream DPO, not for Adaption
#   - recommended_action: excluded so model must independently arrive at the right action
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
# length: "detailed" — coaching responses are multi-paragraph with phone numbers and steps
# hallucination_mitigation: ON — blueprint cites real agencies/URLs; grounding helps verify
# safety_categories: empty — fraud education content could get false-flagged
BRAND_CONTROLS = {
    "blueprint": BLUEPRINT,
    "length": "detailed",
    "hallucination_mitigation": True,
}


# =====================================================================
# HELPERS
# =====================================================================

def save_json(obj, path):
    """Best-effort JSON dump of an SDK response object."""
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


def save_run_metadata(run_dir, dataset_id, blueprint_version, notes=""):
    """Save a run_metadata.json with config snapshot for reproducibility."""
    meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset_id": dataset_id,
        "csv_path": CSV_PATH,
        "blueprint_version": blueprint_version,
        "blueprint_text": BLUEPRINT,
        "recipes": RECIPES,
        "context_columns": CONTEXT_COLS,
        "brand_controls": {k: v for k, v in BRAND_CONTROLS.items() if k != "blueprint"},
        "notes": notes,
    }
    path = run_dir / "run_metadata.json"
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  -> saved {path}")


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

def run_full(client, run_dir):
    """Full pipeline: upload → estimate → confirm → run → download → evaluate."""

    # 1. Upload
    print("\n=== 1. Upload ===")
    if not Path(CSV_PATH).exists():
        print(f"{CSV_PATH} not found. Run holdout_split.py first to generate it.")
        sys.exit(1)
    upload = client.datasets.upload_file(CSV_PATH)
    dataset_id = upload.dataset_id
    print(f"dataset_id = {dataset_id}")
    print(f"run directory = {run_dir}")
    save_json(upload, run_dir / "01_upload.json")

    # Generate idempotency key from run directory name
    idempotency_key = f"elder-fraud-{run_dir.name}"

    # Save run metadata for reproducibility
    save_run_metadata(run_dir, dataset_id, blueprint_version="v3")

    # 2. Wait for ingestion
    print("\n=== 2. Ingestion ===")
    ds = wait_for_ingestion(client, dataset_id)
    print(f"rows ingested: {ds.row_count}")
    save_json(ds, run_dir / "02_ingested.json")

    # 3. Estimate
    print("\n=== 3. Estimate (no credits spent) ===")
    quote = client.datasets.run(
        dataset_id,
        column_mapping=COLUMN_MAPPING,
        recipe_specification={"recipes": RECIPES},
        brand_controls=BRAND_CONTROLS,
        job_specification={"idempotency_key": idempotency_key},
        estimate=True,
    )
    credits = getattr(quote, "estimated_credits_consumed", "?")
    minutes = getattr(quote, "estimated_minutes", "?")
    print(f"  estimated credits: {credits}")
    print(f"  estimated minutes: {minutes}")
    save_json(quote, run_dir / "03_quote.json")

    # 4. Confirm
    print("\n=== 4. Confirm ===")
    print(f"This will spend ~{credits} credits and take ~{minutes} minutes.")
    print(f"Once started, the run continues server-side — safe to close laptop after step 5.")
    confirm = input("Proceed? [y/N] ").strip().lower()
    if confirm != "y":
        print(f"Aborted. dataset_id={dataset_id}")
        print(f"Resume: python run_adaption.py --resume {dataset_id} --run-dir {run_dir}")
        return

    # 5. Kick off run
    print("\n=== 5. Run ===")
    run = client.datasets.run(
        dataset_id,
        column_mapping=COLUMN_MAPPING,
        recipe_specification={"recipes": RECIPES},
        brand_controls=BRAND_CONTROLS,
        job_specification={"idempotency_key": idempotency_key},
    )
    save_json(run, run_dir / "04_run_started.json")
    print(f"Run started. dataset_id = {dataset_id}")
    print(f">>> You can safely close your laptop now. <<<")
    print(f">>> To resume: python run_adaption.py --resume {dataset_id} --run-dir {run_dir} <<<")
    print()

    # 6. Wait (optional — Ctrl+C to close laptop)
    print("Waiting for run to complete (Ctrl+C to exit — run continues server-side)...")
    try:
        ds_done = wait_for_run(client, dataset_id)
        save_json(ds_done, run_dir / "05_run_complete.json")
        print(f"Run complete. status={ds_done.status}")
    except KeyboardInterrupt:
        print(f"\nInterrupted. Run continues server-side.")
        print(f"Resume: python run_adaption.py --resume {dataset_id} --run-dir {run_dir}")
        return

    # 7–8. Download + evaluate
    download_and_evaluate(client, dataset_id, run_dir)


def download_and_evaluate(client, dataset_id, run_dir):
    """Download adapted CSV and poll evaluation."""

    # 7. Download
    print(f"\n=== 7. Download (dataset_id={dataset_id}) ===")
    try:
        content = client.datasets.download(dataset_id, file_format="csv")
        out_path = run_dir / "adapted_output.csv"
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
        save_json(ev, run_dir / "evaluation.json")
        print_evaluation(ev)
    except Exception as e:
        print(f"  evaluation polling failed: {e}")

    # 9. Summary
    print("\n=== Done ===")
    print(f"All artifacts in {run_dir}/")
    print(f"Key files:")
    print(f"  {run_dir}/run_metadata.json   — config snapshot")
    print(f"  {run_dir}/adapted_output.csv  — the adapted dataset")
    print(f"  {run_dir}/evaluation.json     — quality scores")
    print(f"\nNext steps:")
    print(f"  python inspect_adapted.py {run_dir}/adapted_output.csv training_rows.csv")


def main():
    load_env()
    api_key = os.environ.get("ADAPTION_API_KEY")
    if not api_key:
        print("ADAPTION_API_KEY not set. Add to .env or export it.")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Run Adaption platform pipeline")
    parser.add_argument("--resume", metavar="DATASET_ID",
                        help="Resume from a previous run (skip upload, go to download)")
    parser.add_argument("--run-dir", metavar="PATH",
                        help="Specify run directory (default: auto-increment)")
    parser.add_argument("--estimate-only", action="store_true",
                        help="Upload and estimate only — no credits spent")
    args = parser.parse_args()

    client = Adaption(api_key=api_key)

    if args.resume:
        if args.run_dir:
            run_dir = Path(args.run_dir)
            run_dir.mkdir(parents=True, exist_ok=True)
        else:
            run_dir = next_run_dir()
        print(f"Resuming dataset_id={args.resume} into {run_dir}")
        download_and_evaluate(client, args.resume, run_dir)
    elif args.estimate_only:
        run_dir = next_run_dir()
        print(f"\n=== Upload + Estimate Only ({run_dir}) ===")
        upload = client.datasets.upload_file(CSV_PATH)
        dataset_id = upload.dataset_id
        ds = wait_for_ingestion(client, dataset_id)
        print(f"dataset_id={dataset_id}, rows={ds.row_count}")
        idempotency_key = f"elder-fraud-{run_dir.name}"
        quote = client.datasets.run(
            dataset_id,
            column_mapping=COLUMN_MAPPING,
            recipe_specification={"recipes": RECIPES},
            brand_controls=BRAND_CONTROLS,
            job_specification={"idempotency_key": idempotency_key},
            estimate=True,
        )
        credits = getattr(quote, "estimated_credits_consumed", "?")
        minutes = getattr(quote, "estimated_minutes", "?")
        print(f"Estimated: {credits} credits, {minutes} minutes")
        print(f"To proceed: python run_adaption.py")
        save_json(quote, run_dir / "03_quote.json")
        save_run_metadata(run_dir, dataset_id, blueprint_version="v3",
                          notes="estimate only")
    else:
        run_dir = next_run_dir()
        print(f"Starting new run in {run_dir}")
        run_full(client, run_dir)


if __name__ == "__main__":
    main()
