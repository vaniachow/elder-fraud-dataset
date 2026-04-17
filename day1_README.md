# Day 1 — Dry-run experiment

## Goal

Prove the Adaption SDK code path end-to-end on **3 rows** before authoring the real 190. The point is not to produce training data — it is to learn exactly what the SDK's response objects look like, so the Day 6 real run does not surprise us with unknown attribute names.

## Files

- `dryrun_3rows.csv` — three rows from Appendix D of the implementation plan: an original Cantonese police-impersonation scam, its legitimate contrast twin, and a Mandarin grandparent-scam edge case. All 16 schema columns populated.
- `day1_dryrun.py` — the experiment script. Corrected API calls throughout (uses `datasets.get()` not `get_status`; polls `get_evaluation()` separately because evaluation is async; uses attribute-safe `getattr()` calls rather than hard-coding field names I have not personally verified).
- `day1_artifacts/` — created on first run; holds JSON dumps of every response object.

## Prerequisites

```bash
pip install adaption
```

The script auto-loads `ADAPTION_API_KEY` from a sibling `.env` file — already
set up at the repo root. No `export` needed. If you prefer an environment
variable, it takes precedence.

## Run

```bash
cd /c/Users/vcbee/elder-fraud-dataset
python day1_dryrun.py
```

The script pauses after printing the cost estimate. Press `y` to proceed to the real run, anything else to abort with **zero credits** spent.

## What the script does, step by step

1. Upload `dryrun_3rows.csv` via `datasets.upload_file()`.
2. Poll `datasets.get()` until `row_count` is populated. Both `get()` and `get_status()` exist in the SDK — we use `get()` because it returns the richer `Dataset` object (full schema, not just status).
3. Call `datasets.run(..., estimate=True)` and print the quote object. This consumes no credits.
4. Pause for your confirmation.
5. Run for real with `reasoning_traces` enabled and the elder-coaching `blueprint`. Per `sdk_reference.md`, SDK 0.3.1 only exposes three recipes (`reasoning_traces`, `deduplication`, `prompt_rephrase`) — `preference_pairs` and `prompt_metadata_injection` do NOT exist and are not set. `deduplication` and `prompt_rephrase` stay OFF by design.
6. `wait_for_completion()` blocks until the dataset reaches a terminal status.
7. `download(file_format="csv")` returns a signed URL string; we fetch it with `httpx.get()` and write the CSV into `day1_artifacts/`.
8. Poll `get_evaluation()` separately. Evaluation runs asynchronously from adaptation — the evaluation guide is explicit that `.quality` fields remain empty until evaluation succeeds independently.

## What to inspect after the run

Every response object is dumped to JSON in `day1_artifacts/`. The three that matter most:

- **`03_quote.json`** — the real field names on the estimate response. Confirmed from types: `estimated_credits_consumed` (alias `estimatedCreditsConsumed`) and `estimated_minutes` (alias `estimatedMinutes`).
- **`06_adapted_output.csv`** — the actual adapted rows, fetched from the signed URL in `06_download_url.txt`. This shows what column the `reasoning_traces` recipe adds and what shape it takes.
- **`07_evaluation.json`** — confirms that `quality.score_before`, `score_after`, `improvement_percent`, `percentile_after`, `grade_before`, `grade_after` exist as `sdk_reference.md` documents.

## Expected credit cost

Low — 3 rows, one recipe. The estimate will show the exact number. If it is more than ~5 credits, pause and investigate before confirming.

## What this experiment explicitly does NOT do

- Does not enable `preference_pairs` or `prompt_metadata_injection`. Verified from SDK 0.3.1 type stubs (`sdk_reference.md`): neither recipe exists. The `rejected_completion` column is retained for downstream DPO training outside Adaption.
- Does not use `deduplication` or `prompt_rephrase`. Both stay off for the life of this dataset by design — dedup would collapse our contrast pairs, rephrase would de-contrast them.

## Day 1 completion checklist

Tick these off before moving to Day 2:

- [ ] Upload + ingestion path works without error
- [ ] Quote-object field names confirmed against `sdk_reference.md`
- [ ] Adaptation run completes without error
- [ ] `reasoning_traces` produces visible output in `06_adapted_output.csv`
- [ ] The reasoning traces cite cultural levers by the English names the blueprint listed (filial piety, authority deference, etc.) — this is the blueprint working as intended
- [ ] `get_evaluation()` returns `quality.score_*` fields as documented
- [ ] Any field-name corrections merged into §6 / Appendix E of `plan_v1.md`
- [ ] FBI IC3 + SFPD + NYC Chinatown fraud bulletins bookmarked for the Day 7 dataset card
- [ ] Two bilingual friends identified and scheduled for the Day 4 inter-rater session

## If something goes wrong

**`ADAPTION_API_KEY is not set`** — the `.env` at the repo root must contain `ADAPTION_API_KEY=pt_live_...`. The script auto-loads it, but only from the current working directory.

**Download URL 403 / 401** — the signed URL from `datasets.download()` is short-lived. Re-run just the download step promptly, or re-fetch the URL.

**Quote object has different field names** — Compare against `sdk_reference.md`. If types have drifted, update that file.

**Evaluation stuck in `pending`** — evaluation is async and independent of the adapt job; it can trail by minutes. The timeout in `wait_for_evaluation()` is 900s; bump if needed. `skipped` is a legitimate terminal status (e.g., if the run was too small).

## After Day 1

When every box above is ticked, update `plan_v1.md`:
- §6 (Day 6 platform runs) — correct any field names that turned out to be different
- Appendix E (Corrected SDK snippets) — make sure the snippets match what actually worked

Then begin Day 2: write the first 30 rows.
