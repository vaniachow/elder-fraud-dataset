#!/usr/bin/env python3
"""
Day 1 dry-run experiment for chinese-american-elder-fraud-qa.

Purpose
-------
1. Verify the Adaption SDK code path end-to-end on 3 rows, BEFORE authoring
   the real 190.
2. Learn the exact shape of SDK response objects (quote, dataset, evaluation)
   by printing and JSON-dumping them, so the Day 6 real run does not surprise
   us with unknown attribute names.
3. Burn minimal credits — 3 rows, one confirmed recipe (reasoning_traces).

Usage
-----
    cd "/path/to/adaptation labs"
    pip install adaption
    export ADAPTION_API_KEY=pt_live_...
    python day1_dryrun.py

The script will:
 - Auto-load ADAPTION_API_KEY from a sibling .env if present
 - Upload dryrun_3rows.csv
 - Wait for ingestion (polls datasets.get() so we can read .row_count; the
   minimal get_status() exists but returns less)
 - Call run() with estimate=True and PRINT the quote object (no credits)
 - Pause and require 'y' confirmation before the real run
 - Call run() for real with reasoning_traces + the elder-coaching blueprint
 - Wait for completion, then call download() which returns a signed URL;
   httpx.get() pulls the actual adapted CSV
 - Poll get_evaluation SEPARATELY (evaluation is async from adaptation —
   per the Adaption evaluation guide, .quality fields remain empty until
   evaluation succeeds independently)
 - Save every response object to ./day1_artifacts/ for inspection
"""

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


# ---------- Configuration ----------
CSV_PATH = "dryrun_3rows.csv"
ARTIFACTS_DIR = Path("day1_artifacts")
ARTIFACTS_DIR.mkdir(exist_ok=True)

# Blueprint v2 — revised after Day 1 finding that v1 presupposed fraud and
# caused the safe row (cdef-015) to be misclassified. Key change: lead with
# classification, then branch. See journal.md Day 1 entry.
BLUEPRINT = (
    "You are coaching the adult child of a first-generation Chinese-American "
    "elder who may forward this message for advice. First, determine whether "
    "the message is legitimate, fraudulent, or ambiguous. State your verdict "
    "plainly in the opening sentence. "
    "If fraudulent or ambiguous: name the cultural lever being exploited "
    "(filial piety, authority deference, face-saving, fear of home-country "
    "authorities, health anxiety, fortune/superstition) by its English name, "
    "and cite the specific fraud signal (isolation tactic, urgency, credential "
    "ask, advance fee, unverifiable authority claim). "
    "If legitimate: explain the verified signals that confirm authenticity — "
    "such as a reference to a case the recipient initiated, a publicly listed "
    "official number, or the absence of any fund-transfer request. Do not "
    "search for fraud where none exists. "
    "In all cases, end with a concrete next step the family can take together: "
    "a phone number to call, an official channel to verify through, or a "
    "person to consult. Do not hedge. Do not output disclaimers. Write at a "
    "reading level accessible to a non-technical adult child."
)

# Day 1 uses ONLY reasoning_traces. Verified from adaption 0.3.1 type stubs
# (see sdk_reference.md): the SDK exposes exactly three recipes —
# reasoning_traces, deduplication, prompt_rephrase. preference_pairs and
# prompt_metadata_injection DO NOT EXIST and must not be set.
# deduplication and prompt_rephrase stay OFF for this dataset by design:
# dedup would collapse our contrast pairs, rephrase would de-contrast them.
RECIPES = {"reasoning_traces": True}

CONTEXT_COLS = [
    "language",
    "channel",
    "cultural_lever",
    "reasoning_tag",
    "target_demographic",
    "sub_type",
]

COLUMN_MAPPING = {
    "prompt": "text",
    "completion": "completion",
    "context": CONTEXT_COLS,
}

BRAND_CONTROLS = {
    "hallucination_mitigation": True,
    "length": "detailed",
    "safety_categories": ["harassment", "hate"],
    "blueprint": BLUEPRINT,
}


# ---------- Helpers ----------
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


def wait_for_ingestion(client, dataset_id, timeout_s=120):
    start = time.time()
    while True:
        ds = client.datasets.get(dataset_id)
        if getattr(ds, "row_count", None) is not None:
            return ds
        if time.time() - start > timeout_s:
            raise TimeoutError("Ingestion did not complete in time")
        time.sleep(2)


def wait_for_evaluation(client, dataset_id, timeout_s=900):
    """Evaluation is async and runs independently of the adapt job."""
    start = time.time()
    while True:
        ev = client.datasets.get_evaluation(dataset_id)
        if getattr(ev, "status", None) in ("succeeded", "failed", "skipped"):
            return ev
        if time.time() - start > timeout_s:
            raise TimeoutError("Evaluation did not complete in time")
        time.sleep(5)


# ---------- Main ----------
def main():
    load_env()  # auto-load .env sitting next to this script
    api_key = os.environ.get("ADAPTION_API_KEY")
    if not api_key:
        print("ADAPTION_API_KEY is not set. Add it to .env or export it, then retry.")
        sys.exit(1)
    if not Path(CSV_PATH).exists():
        print(f"{CSV_PATH} not found. Run this script from the folder that contains it.")
        sys.exit(1)

    client = Adaption(api_key=api_key)

    # 1. Upload
    print("\n=== 1. Upload ===")
    upload = client.datasets.upload_file(CSV_PATH)
    dataset_id = upload.dataset_id
    print(f"dataset_id = {dataset_id}")
    save_json(upload, "01_upload.json")

    # 2. Wait for ingestion (polls get(), NOT get_status)
    print("\n=== 2. Wait for ingestion ===")
    ds = wait_for_ingestion(client, dataset_id)
    print(f"rows ingested: {ds.row_count}")
    print(f"status:        {getattr(ds, 'status', '(unknown)')}")
    save_json(ds, "02_ingested.json")

    # 3. Estimate (no credits)
    print("\n=== 3. Estimate (no credits consumed) ===")
    quote = client.datasets.run(
        dataset_id,
        column_mapping=COLUMN_MAPPING,
        recipe_specification={"recipes": RECIPES},
        brand_controls=BRAND_CONTROLS,
        estimate=True,
    )
    print("Quote object fields (inspect these — they are the source of truth):")
    try:
        pprint(vars(quote))
    except TypeError:
        pprint(quote)
    save_json(quote, "03_quote.json")

    # 4. Confirm
    print("\n=== 4. Confirm real run ===")
    print("Inspect the quote above. If the estimated cost/duration looks reasonable,")
    print("type 'y' to proceed with the real run. Anything else aborts with zero credits spent.")
    confirm = input("Proceed? [y/N] ").strip().lower()
    if confirm != "y":
        print("Aborted by user. All artifacts so far are in day1_artifacts/")
        return

    # 5. Real run
    print("\n=== 5. Real run ===")
    run = client.datasets.run(
        dataset_id,
        column_mapping=COLUMN_MAPPING,
        recipe_specification={"recipes": RECIPES},
        brand_controls=BRAND_CONTROLS,
    )
    save_json(run, "04_run_kicked_off.json")
    print("Run kicked off. Waiting...")

    # 6. Wait for adaptation
    print("\n=== 6. Wait for adaptation ===")
    client.datasets.wait_for_completion(dataset_id, timeout=1800)
    ds_done = client.datasets.get(dataset_id)
    save_json(ds_done, "05_dataset_after_run.json")
    print(f"dataset status: {getattr(ds_done, 'status', '(unknown)')}")
    # The compact evaluation_summary on the dataset object may populate here too
    if hasattr(ds_done, "evaluation_summary"):
        print(f"evaluation_summary (compact mirror): {ds_done.evaluation_summary}")

    # 7. Download adapted data
    # Day 1 finding: download() returns the CSV content directly as a string,
    # NOT a signed URL. Write it straight to disk.
    print("\n=== 7. Download adapted data ===")
    try:
        content = client.datasets.download(dataset_id, file_format="csv")
        out_path = ARTIFACTS_DIR / "06_adapted_output.csv"
        out_path.write_text(str(content), encoding="utf-8")
        print(f"  -> adapted CSV written to {out_path} ({len(str(content))} chars)")
    except Exception as e:
        print(f"  download failed: {e}")

    # 8. Evaluation — async from adaptation; poll separately
    print("\n=== 8. Evaluation (polling separately — eval is async) ===")
    try:
        ev = wait_for_evaluation(client, dataset_id)
        save_json(ev, "07_evaluation.json")
        print(f"evaluation status: {ev.status}")
        quality = getattr(ev, "quality", None)
        if ev.status == "succeeded" and quality is not None:
            print(f"  score_before:     {getattr(quality, 'score_before', 'n/a')}")
            print(f"  score_after:      {getattr(quality, 'score_after', 'n/a')}")
            print(f"  improvement_%:    {getattr(quality, 'improvement_percent', 'n/a')}")
            print(f"  percentile_after: {getattr(quality, 'percentile_after', 'n/a')}")
        else:
            print("  quality metrics not available (status was "
                  f"{ev.status}; .quality was {quality})")
    except Exception as e:
        print(f"  get_evaluation flow failed: {e}")

    print("\n=== Done ===")
    print(f"All artifacts in {ARTIFACTS_DIR}/")
    print("Inspect 03_quote.json, 06_adapted_output.*, and 07_evaluation.json.")
    print("Update §6 and Appendix E of implementation_plan.md with any field-name")
    print("corrections you discover before starting Day 2 row authoring.")


if __name__ == "__main__":
    main()
