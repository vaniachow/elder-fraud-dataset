# Adaption SDK 0.3.1 — Authoritative Reference

Verified by inspecting `adaption/types/*.py` (Stainless-generated from the OpenAPI spec). This is the ground truth for the installed SDK; use it over the public docs when they disagree.

Package: `adaption==0.3.1` at `C:\Users\vcbee\Miniconda3\Lib\site-packages\adaption`

---

## Recipes — the only three that exist

From `types/dataset_run_params.py::RecipeSpecificationRecipes`:

| Recipe | Type | Docstring |
|---|---|---|
| `deduplication` | `bool` | Remove near-duplicate rows |
| `prompt_rephrase` | `bool` | Rephrase prompts for variety and clarity |
| `reasoning_traces` | `bool` | Add reasoning traces (chain-of-thought) to completions |

**Do not exist in 0.3.1:**
- `preference_pairs` — assumed in plan §6 / Appendix E. Does not exist. DPO-style negative signal must be handled differently (e.g., hand-authored `rejected_completion` column kept for downstream finetuning, not passed to Adaption).
- `prompt_metadata_injection` — assumed in plan §6 / Appendix E. Does not exist. For metadata to actually influence generated completions, either:
  1. Use the `context` column list in `column_mapping` (it IS a real field — see below) and trust the backend to condition on it, OR
  2. Inline the metadata into the `prompt` column text itself at row-authoring time, OR
  3. Switch to `chat` column-mapping and embed metadata in a system turn.

Plan §11 called this risk at "Medium likelihood / High impact" — confirmed.

Omitted recipes use backend defaults (per `RecipeSpecification` docstring).

---

## `column_mapping` — confirmed fields

From `ColumnMapping`:

| Field | Required | Type | Purpose |
|---|---|---|---|
| `prompt` | **yes** | str | Column to use as the prompt/instruction field |
| `completion` | no | str | Column to use as the completion/response field |
| `chat` | no | str | Column containing chat/conversation data (alternative to prompt+completion) |
| `context` | no | `Sequence[str]` | Columns to include as context |

Matches plan §3 design.

---

## `brand_controls` — confirmed fields

From `BrandControls`:

| Field | Type | Notes |
|---|---|---|
| `blueprint` | str | Freeform brand/style instructions injected as system prompt for every generated completion |
| `hallucination_mitigation` | bool | Enable web-search grounding |
| `length` | `Literal["minimal","concise","detailed","extensive"]` | Response length |
| `safety_categories` | `Sequence[str]` | Category names to filter on |

Matches plan §2.

---

## `job_specification` — two fields

| Field | Type | Notes |
|---|---|---|
| `idempotency_key` | str | Client-generated key for safe retries; duplicate launches return the original response |
| `max_rows` | float | Cap rows processed per run (useful for cheaper test runs) |

Not in plan. `max_rows` is worth using for Day 1's 3-row dry run instead of building a separate throwaway CSV.

---

## Top-level `datasets.run()` request shape

```python
client.datasets.run(
    dataset_id,
    brand_controls={...},
    column_mapping={"prompt": "text", "completion": "completion", "context": [...]},
    estimate=True,          # validates + returns quote, does not start run
    job_specification={...},
    recipe_specification={
        "recipes": {"reasoning_traces": True, "deduplication": False, "prompt_rephrase": False},
        "version": "..."    # optional; allows evolution
    },
)
```

---

## Response shapes

### `DatasetRunResponse` (from `client.datasets.run(...)`)

| Attribute | Type | Notes |
|---|---|---|
| `estimate` | bool | True if this was `estimate=True` |
| `estimated_credits_consumed` | float | Pydantic alias `estimatedCreditsConsumed` |
| `estimated_minutes` | float | Pydantic alias `estimatedMinutes` |
| `run_id` | `Optional[str]` | `None` for estimate-only requests |

### `Dataset` (from `client.datasets.get(dataset_id)`)

| Attribute | Type | Notes |
|---|---|---|
| `dataset_id` | str | |
| `name` | `Optional[str]` | |
| `status` | `Literal["pending","running","succeeded","failed"]` | **Only these four values.** Plan §6 polls for `"uploading"`/`"ingesting"` — those strings never appear. |
| `row_count` | `Optional[int]` | `None` until ingest is complete — use this as the "ingest done" signal |
| `created_at` / `updated_at` | datetime | |
| `run_id` | `Optional[str]` | Active run ID |
| `configured_column_mapping` | `Optional[ConfiguredColumnMapping]` | `prompt/completion/chat/context` mirror |
| `progress` | `Optional[Progress]` | `.percent`, `.processed_rows`, `.total_rows` |
| `evaluation_summary` | `Optional[EvaluationSummary]` | Compact mirror; use `get_evaluation()` for authoritative numbers |
| `error` | `Optional[Error]` | `.message` if status == `"failed"` |

### `DatasetGetEvaluationResponse` (from `client.datasets.get_evaluation(dataset_id)`)

| Attribute | Type | Notes |
|---|---|---|
| `dataset_id` | str | |
| `status` | `Optional[str]` | `"pending" \| "running" \| "succeeded" \| "failed" \| "skipped"` — five values (one more than `Dataset.status`) |
| `quality` | `Optional[Quality]` | None until evaluation completes |
| `raw_results` | `Optional[Dict[str, object]]` | Advanced payload, None until done |

### `Quality` (nested on evaluation response)

| Attribute | Type | Notes |
|---|---|---|
| `score_before` | `Optional[float]` | 0–10 |
| `score_after` | `Optional[float]` | 0–10 |
| `improvement_percent` | `Optional[float]` | Relative improvement |
| `percentile_after` | `Optional[float]` | 0–100 rank |
| `grade_before` | `Optional[str]` | Letter A–E |
| `grade_after` | `Optional[str]` | Letter A–E |

`grade_before`/`grade_after` are real top-level fields on `Quality` — plan §2 says "letter grades" without attribute names; these are the names.

### `EvaluationSummary` (nested on `Dataset`)

Same fields as `Quality` **except** `percentile_after` is absent and `raw_results` is not mirrored. For percentile or raw payload you must call `get_evaluation()`.

---

## Corrected plan snippets

### Ingest poll (plan §6 Step 1 has a bug)

```python
# WRONG (plan Appendix E):
# while ds.status not in ("uploading", "ingesting"): ...

# RIGHT — use row_count as the "ingest done" signal:
while True:
    ds = client.datasets.get(upload.dataset_id)
    if ds.row_count is not None:
        break
    time.sleep(2)
```

### Recipes block (plan §6 / Appendix E)

```python
recipe_specification={
    "recipes": {
        "reasoning_traces": True,
        "deduplication": False,
        "prompt_rephrase": False,
        # preference_pairs, prompt_metadata_injection: NOT AVAILABLE in 0.3.1
    }
}
```

### Evaluation poll

```python
while True:
    ev = client.datasets.get_evaluation(dataset_id)
    if ev.status in ("succeeded", "failed", "skipped"):
        break
    time.sleep(5)
if ev.status == "succeeded" and ev.quality:
    q = ev.quality
    print(q.score_before, q.score_after, q.improvement_percent,
          q.percentile_after, q.grade_before, q.grade_after)
```

---

## Output columns added by the platform (Day 1 finding)

The adapted CSV retains all original columns and adds three new ones:

| Column | Description |
|---|---|
| `enhanced_prompt` | Original `text` + context columns inlined into a single prompt block |
| `enhanced_completion` | Longer, richer completion generated under the blueprint voice |
| `reasoning_trace` | Full chain-of-thought analysis |

## File formats accepted

Per public docs (not in types): `.csv`, `.json`, `.jsonl`, `.parquet`.

## Download behavior (Day 1 finding)

`client.datasets.download(dataset_id, file_format="csv")` returns the **CSV content directly as a string**, NOT a signed URL. Write it to disk with `.write_text()`. The type annotation says `-> str` and the `DatasetDownloadResponse` is aliased to `object` — the actual return is the file content.

## Upload entrypoint

`client.datasets.upload_file(path)` → returns `UploadCompleteByIDResponse` with `.dataset_id`.

## Async equivalent

`AsyncAdaption` mirrors `Adaption`; same type shapes.

---

## Plan implications

1. **Drop `preference_pairs`** from §6 code. Keep `rejected_completion` column in the CSV as future-proofing for a downstream DPO trainer outside Adaption, but do not reference it in `column_mapping` or any recipe.
2. **Drop `prompt_metadata_injection`** from §6 code. Rely on `context` column list. If the post-run diff shows metadata is not materially changing outputs, fall back to inlining a short `[lang=cantonese, channel=wechat_1to1, demographic=elder_immigrant]` tag at the front of the `text` column for the Adaption run only (store as `text_for_adaption` so the raw `text` is preserved).
3. **Fix the ingest poll** — use `row_count is not None`, not status strings.
4. **Use `job_specification.max_rows`** for Day 1's 3-row dry run rather than a separate CSV.
5. Risk §11 rows for recipe naming can be marked resolved/decided.
