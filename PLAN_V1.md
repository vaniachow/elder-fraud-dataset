# Chinese American Elder & Community Fraud Dataset — Implementation Plan

**Author:** Vania
**Target submission:** Adaptive Data Uncharted Data Challenge
**Working title:** `chinese-american-elder-fraud-qa`
**Scope:** First-generation Chinese-American elders and the adult children who help them. **International students are out of scope for v1** and reserved for a v2 release (see §13).
**Target size:** ~190 rows authored (165 working set + 25 held-out eval)
**Target demographic mix:** ~70% `elder_immigrant`, ~20% `adult_child_caregiver`, ~10% cross-demographic edge cases (including a small, deliberate `international_student` slice used only to model inter-generational family dynamics — not as a primary audience)
**Timeline:** 7 working days (~16 hours total)
**Last revised:** 2026-04-16 (v2 — narrowed to elder focus)

---

## 0. TL;DR

A small, hand-authored, trilingual (Mandarin / Cantonese / English) and tri-script (simplified / traditional / romanized) fraud-recognition dataset **focused specifically on first-generation Chinese-American elders and the adult children who help them**. Built around contrastive pairs where metadata operationally changes the correct response. Grounded in FBI, IC3, FCC, and SFPD reports on Chinese-community elder fraud, shaped by the audit discipline that took the Tamil v6 dataset from "metadata-bloated" to "metadata-operational," and enhanced through Adaption's `reasoning_traces` + `preference_pairs` recipes with a purpose-built `blueprint` that encodes a culturally-aware elder-coaching voice. Released under CC-BY-4.0 through a gated HuggingFace request form to reduce misuse risk.

**Why narrow to elders:** the honorable mentions (Tamil v6, Tri-Fraud India) both won by going deep on one community and one context rather than broad across two. Narrow lets per-sub_type counts hit 12–15 rows (statistically honest), keeps the blueprint voice coherent, preserves a single personal-story card opening, and concentrates on the genuinely empty space (elder-diaspora-cultural-levers) rather than semi-covered ground (English-speaking students). International-student fraud is a strong v2 release — one narrow dataset per round beats one broad dataset.

The win condition is not size or score. It is: *every metadata column demonstrably changes the correct answer*, and the dataset card is honest enough about its limitations that a judge remembers it.

---

## 1. What the honorable mentions actually teach us

Before any schema or code, internalize what the two precedent datasets did:

**Vinod's Tamil Agricultural Advisory v6** did not win by being big (195 rows). It won by being *structurally audited*. His v5 had metadata columns that looked good on paper (`season`, `growth_stage`) but were non-operational — 85% of rows had `season: all` and 61% had `growth_stage: all`. The metadata was decorative, not functional. v6 fixed the *structure*, not the size: 25 new rows containing 8 contrastive pairs, 4 negative-space (teaching when not to act), and 4 ambiguous-diagnosis rows. His Adaptive Data score went *down* from 8.2 to 7.8 — and he published that fact. The honesty about the tradeoff is what made the dataset card land.

**Karan's Tri-Fraud Alerts India** showed that the Adaption platform itself can produce a dramatic quality jump (E → A, ~390% improvement, 57th percentile) on a multilingual fraud dataset when the underlying rows are well-structured. His post-run priorities — contrastive pairs, edge cases, false-positive reduction — map exactly to what would have made the dataset score higher still. His experience is free evidence that our format (multilingual fraud, contrastive design) is one the platform handles well.

**The combined lesson:** structure beats size *and* scope beats breadth. A 175-row narrow dataset that passes a strict audit will out-perform both a 400-row dataset that doesn't and a 175-row dataset spread across two audiences. We design the audit *first*, then write rows to pass it — within a single, coherent audience.

---

## 2. Platform-accurate foundation

These are the SDK facts, corrected from my earlier draft after reading the Adaption docs directly:

**SDK install and auth.** `pip install adaption`; authenticate with `Adaption(api_key=...)` or the `ADAPTION_API_KEY` environment variable. API keys are created at `adaptionlabs.ai/app/settings?tab=api_keys`.

**Column mapping.** The `column_mapping` argument to `datasets.run()` accepts `prompt` (required), `completion`, `chat`, and `context` (a list of column names). Our design uses `prompt`, `completion`, and a 5–7 column `context` list.

**Recipes.** `reasoning_traces` is confirmed in the public docs. `deduplication` and `prompt_rephrase` are referenced by name in the reasoning-traces guide. Before Day 5, open the in-app API reference sidebar and confirm the full recipe list (`preference_pairs` and `prompt_metadata_injection` are plausible but not explicitly documented on the public pages I retrieved). Do not hard-code recipe assumptions that don't survive that check.

**Brand controls.** Four fields: `length` (`minimal` | `concise` | `detailed` | `extensive`), `safety_categories` (list of category names), `hallucination_mitigation` (bool, web-search grounding), and **`blueprint`** — a freeform string for voice and persona. The blueprint is the single most underused field on the platform for culturally-grounded work; we use it heavily.

**Evaluation.** `client.datasets.get_evaluation(dataset_id)` returns an object with `.status` (`pending` | `running` | `succeeded` | `failed` | `skipped`) and `.quality` containing `score_before`, `score_after` (0–10 scale), `improvement_percent`, `percentile_after`, and letter grades. Evaluation runs *asynchronously and independently* of the adapt job — it may still be pending after the job completes. Poll separately. The compact `evaluation_summary` on `client.datasets.get()` is a mirror for dashboards; use `get_evaluation()` for the authoritative numbers.

**Cost preview.** Always pass `estimate=True` before a real run. Don't assume the quote object's field names — print the object first and access attributes by inspection.

---

## 3. Schema (v1, freezable after Day 3 audit)

Sixteen columns. Every column answers the question: *does this change the correct response, or could it?*

| # | Column | Example values | Role |
|---|---|---|---|
| 1 | `id` | `cdef-001` | Stable identifier |
| 2 | `text` | Actual message / transcript / scenario (hand-authored) | Model input |
| 3 | `text_english_gloss` | Translation for judges and non-native evaluators | Reviewer aid |
| 4 | `label` | `scam` / `safe` / `ambiguous` | Ground truth |
| 5 | `category` | `fraud` / `legitimate_communication` / `edge_case` | Coarse class (~~`consumer_protection`~~ cut — no sub_type maps to it) |
| 6 | `sub_type` | See Appendix B (20 sub_types, 11 fraud + 9 legitimate) | Fine class |
| 7 | `language` | `mandarin` / `cantonese` / `english` / `code_mixed` | Primary language |
| 8 | `script` | `simplified` / `traditional` / `romanized` / `mixed` — **only when it varies independently of language** | See §3.2 |
| 9 | `channel` | `phone_call` / `sms` / `wechat_1to1` / `wechat_group` / `email` / `in_person` | Context that can flip action |
| 10 | `target_demographic` | `elder_immigrant` (~70%) / `adult_child_caregiver` (~20%) / `cross_demo_edge` (~10%, includes a small `international_student` or `recent_arrival` slice used only for inter-generational edge cases) | Audience |
| 11 | `cultural_lever` | `filial_piety` / `face_saving` / `authority_deference` / `fear_of_home_country_authorities` / `collectivist_pressure` / `health_anxiety` / `fortune_superstition` / `none` | Sociocultural hook |
| 12 | `reasoning_tag` | `urgency_manipulation` / `authority_impersonation` / `isolation_tactic` / `advance_fee` / `credential_theft` / `guaranteed_returns` / `sunk_cost_escalation` / `legitimate_process` / `verified_source` | Why this is / isn't fraud |
| 13 | `context_type` | `original` / `contrast` / `negative_space` / `edge_case` | Structural role |
| 14 | `recommended_action` | Short structured tag (`hang_up_and_verify`, `do_not_transfer_money`, `this_is_legitimate_no_action`, `verify_via_official_channel`, `seek_family_consultation`, `report_to_ftc`) | Classification label |
| 15 | `completion` | Natural-language sentence grounding the action | Training target (this is what `reasoning_traces` chains from) |
| 16 | `rejected_completion` | Hand-authored bad response (e.g., "I'll wire the money right now") — **populated for 10–15 showcase rows only**, not all rows. `preference_pairs` recipe does not exist in SDK 0.3.1; this column is retained for downstream DPO outside Adaption. | DPO negative (subset) |

### 3.1 Design principles (frozen)

- **Metadata must change the answer.** For every metadata column, at least one contrastive pair must exist where that column alone flips `recommended_action`. If a column cannot demonstrate this in at least one pair, it is decoration and should be removed.
- **`completion` carries the sentence, `recommended_action` carries the tag.** This fixes the problem the prior draft had: using a tag as the `completion` would starve `reasoning_traces`, because CoT chains from natural language, not tokens.
- **`rejected_completion` is hand-authored, not platform-synthesized.** For safety-critical content we never let a platform invent "the wrong answer" — we write it ourselves so we control the negative signal. Populated for 10–15 showcase rows only (not all 165) since `preference_pairs` is not available in SDK 0.3.1.
- **`text_english_gloss` can be machine-translated and spot-checked.** Hand-authoring 190 translations is a poor time spend. Use Claude or GPT to generate drafts, then correct errors on bilingual review.

### 3.2 Why `script` survived the collinearity check

Mainland Mandarin on WeChat is almost always simplified. HK Cantonese SMS is almost always traditional. Those rows don't need the `script` column. It earns its place on three row types: romanized diaspora code-mixing (`"Lei hai bin dou ah? Urgent"`), Taiwanese-traditional vs HK-traditional nuance, and rows where a script mismatch is itself a fraud signal (a "real" mainland agency email written in traditional characters is suspicious). Expect `script` to be operational on ~30 rows and redundant on the rest; that is acceptable because on those 30 rows it *does* change the answer.

### 3.3 Columns cut from the prior draft

- `estimated_dollar_loss`: not operational for the model; belongs in a separate analysis column if kept at all.
- Separate `script` for every row: collapsed per §3.2.

---

## 4. Composition target (~190 rows authored, elder-focused)

| Context type | Count | Purpose |
|---|---|---|
| `original` (clear scams) | 72 | Core fraud examples across all fraud sub_types |
| `contrast` (legitimate twins, paired with originals) | 55 | Same surface form, flipped action |
| `negative_space` (ordinary safe messages) | 20 | Reduces false positives (family dinner reminders, friend check-ins, legit marketing) |
| `edge_case` (genuinely ambiguous) | 18 | Forces nuanced reasoning; trains uncertainty handling |
| `training pool subtotal` | **165** | |
| `held_out_eval` | **25** (not in the training CSV — stored separately) | Zero-shot benchmark against reference models |
| **Grand total authored** | **190** | |

Note: 165 rows are sent to Adaption for adaptation. The 25 held-out rows are kept pristine and never uploaded; they are used post-run to benchmark any fine-tuned model against a zero-shot reference (GPT-4 / Claude / Qwen2.5).

### 4.1 Target demographic distribution (elder-focused)

| `target_demographic` | Count | % | Role |
|---|---|---|---|
| `elder_immigrant` | ~116 | 70% | Primary audience; elder receives the message |
| `adult_child_caregiver` | ~33 | 20% | Adult child receives a forwarded message from their parent, or a message *about* their parent ("your mother is in trouble") |
| `cross_demo_edge` | ~16 | 10% | Inter-generational scenarios — e.g., scammer uses the student child as leverage against the elder ("your daughter at Purdue was arrested"), or an adult child receives a forwarded message originally sent to an international-student sibling. International-student rows live here, *never* as primary audience. |

This distribution is deliberate. 70% elder-primary rows keep the blueprint voice coherent. 20% caregiver rows match who the blueprint actually coaches (adult children reading a forwarded scam and deciding what to do). 10% cross-demo edge cases teach inter-generational family dynamics without diluting focus.

### 4.2 Language distribution (target)

| Language | Count | % | Note |
|---|---|---|---|
| Mandarin | 72 | 44% | Primary elder language for mainland-origin families |
| Cantonese | 58 | 35% | Elevated from prior 30% — elder-focused cohort skews more Cantonese than a general-diaspora cohort |
| English (diaspora) | 17 | 10% | Mostly `adult_child_caregiver` rows; English-speaking US-born children reading about their parents |
| Code-mixed | 18 | 11% | Diaspora reality, especially in intergenerational messaging |

### 4.3 Sub_type distribution

See Appendix B for row counts per sub_type. Each fraud sub_type gets at least 8 rows (raised from 6 — narrowing scope bought us this); each legitimate counterpart sub_type gets at least 4 rows; each `cultural_lever` gets at least 10 rows so it is statistically operational rather than anecdotal.

### 4.4 Sub_types emphasized in the elder-focused v1

Narrowing scope reshapes the sub_type list. The five diaspora-specific additions from the prior draft get triaged:

**Keep as primary sub_types (elder-centric):**
- **Blessing scam / 祝福騙局** — in-person Chinatown scam where elders are approached, told a family member has a curse, and convinced to swap jewelry/cash into a "blessed" bag. Concentrated in SF / NYC / LA Chinatowns. Moat row type — LLMs will hallucinate generic advice on this without training signal.
- **Fake 12306 / Alipay / UnionPay account-freeze notices** — targets elders who still maintain mainland accounts for family remittances.

**Reframe as cross-demo edge cases (used sparingly):**
- **F-1 visa / SEVIS status scams** — appear in v1 only as "scammer invokes student child's visa status to pressure the elder" variants. No rows where a student is the direct target.
- **Fake job offer scams ("你被錄取了")** — appear only as "adult child is told by a scammer that their elder parent won a job/consulting gig and needs to verify SSN." Rare, maybe 2 rows.
- **Chinese-language rental scams** — cut from v1 entirely; reserved for v2 student-focused release.

**Moved into the prime elder slate:** caregiver-specific sub_types like *forwarded-from-elder-parent confusion* and *adult-child-caregiver receives a scam claiming parent is in medical emergency* — these are the v1 sub_types that 20% of the rows hit, and they are underrepresented in all existing fraud datasets.

---

## 5. The audit framework (Vinod-style, applied to fraud)

The single most transferable artifact from the Tamil v6 experience is not the dataset itself — it is the audit sheet. Ours adapts the same discipline.

### 5.1 Audit cadence

Audits run at rows **15, 45, 90, and 165**. The first audit is the most important because schema problems caught at row 15 cost 15 rewrites, not 90.

### 5.2 The eight audit questions (raised from seven — added demographic balance)

1. **Metadata operativity.** For each metadata column (`language`, `script`, `channel`, `target_demographic`, `cultural_lever`, `reasoning_tag`), does at least one contrastive pair exist in which *that column alone* flips `recommended_action`? Columns failing this test are either cut or the audit pauses row-writing until at least one such pair is authored. Special case: for `target_demographic`, the audit must find at least one pair where the same message targeting an `elder_immigrant` vs. an `adult_child_caregiver` yields a different action (typically: coach vs. act directly).
2. **Sub_type coverage.** Are all sub_types present? Is any sub_type above 15% of the total (over-represented)? Is any fraud sub_type below 8 rows (under-powered)?
3. **Contrast pair integrity.** Every `original` fraud row should be pairable with at least one `contrast` row that shares surface text and flips the action. Count unpaired originals. Target: ≤15% unpaired.
4. **Language balance.** Are we within 5 percentage points of the target distribution (44/35/10/11)? Is any language under-represented for any fraud sub_type (e.g., zero Cantonese pig-butchering rows)?
5. **Demographic balance.** Are we within 5 points of 70/20/10 for `elder_immigrant` / `adult_child_caregiver` / `cross_demo_edge`? If `cross_demo_edge` drifts above 15%, we are recreating the original spread-too-thin problem — prune and rewrite as elder-primary.
6. **Completion quality.** Sample 10 `completion` fields at random. Are they natural sentences that teach the reasoning? Or are they tag-like ("scam, do not send money")? Tag-like completions are rewritten before the next batch.
7. **Cultural lever distribution.** Does each lever have ≥10 rows? If not, either merge to `other_cultural_lever` with a free-text detail column, or commit to writing more rows on that lever before progressing.
8. **False positive risk.** Do any `negative_space` rows share surface features with `original` scams? If fewer than 3 such "almost looks like a scam but isn't" rows exist, write more — these are where the model actually learns the discrimination.

### 5.3 What counts as a schema rewrite vs. a row edit

A schema rewrite is triggered when an audit finding can only be fixed by adding, removing, or renaming a column. A row edit is triggered when existing columns can carry the fix. The audit sheet records every schema rewrite with a one-line rationale; the final dataset card transcribes this list verbatim as the "Audit log" section. Publishing our failures is the Vinod move — it is what distinguishes this dataset from one that merely claims to be audited.

### 5.4 Audit sheet format

Columns: `audit_at_row`, `question`, `finding`, `action` (row-edit | schema-rewrite | defer), `rows_affected`, `time_cost_minutes`. One row per finding. Stored as `audit_log.csv` in the final release.

---

## 6. Execution schedule (7 working days, ~16 hours)

### Day 1 — Research, setup, and dry run (2 h)

Install the SDK. Create an API key. Set `ADAPTION_API_KEY`. Read the four guides that matter: `getting-started`, `reasoning-traces`, `safety-and-length-constraints` (for `blueprint`), and `evaluating-dataset-quality`. Open the in-app API reference sidebar and screenshot the full recipe list; this is our authoritative source for recipe names. Pull Kaggle credentials if referencing comparable datasets. Compile a one-page fraud typology from FBI, IC3, FCC, and SFPD sources — URLs will be cited in the dataset card.

Run a throwaway 3-row end-to-end test using dummy data, `estimate=True`, then a real run, to verify the code path works and to learn the shape of the response objects. This is cheap insurance against Day 5 surprises.

### Day 2 — Seed 30 rows (5 h, not 3)

The first 30 rows are where the schema gets stress-tested. Budget accordingly. Write in this order: ten `original` scams spanning all fraud sub_types and the three main languages; ten `contrast` legitimate twins paired with the originals; five `negative_space` safe messages; five `edge_case` ambiguous rows. Each row must fill all 16 columns; no `null`s allowed in metadata on seed rows.

**Writing rules:**
- A scam and its contrast twin should be surface-similar and outcome-different. If a bilingual reader can tell them apart at a glance, the pair is too easy and gets rewritten.
- Every row gets a `reasoning_tag` — this forces articulation of *why* the label is what it is.
- `completion` is a natural sentence. `recommended_action` is the tag. Never conflate them.
- Use natural script conventions. Mainland Mandarin speakers write simplified; HK Cantonese speakers write traditional; diaspora often mixes. Reflect this truthfully.
- Include at least three rows per batch using `isolation_tactic` as a reasoning tag ("don't tell your family" / "this is confidential") — the literature shows this is a dominant Chinese-community fraud signal.

### Day 3 — Audit 1, scale to 90 (3 h)

Run the 7-question audit at row 15 (before scaling). Fix any schema issues before writing more rows. Scale to 90. Run a second audit at row 45 mid-flight.

### Day 4 — Inter-rater validation + audit 2 (2 h)

Send 20 randomly-sampled rows to each of two bilingual validators (ideally one Cantonese-first, one Mandarin-first). Each labels independently on `label`, `sub_type`, and `recommended_action`. Collect back and compute Cohen's kappa per field. Resolve disagreements by discussion, not averaging. Any row where both validators disagree with the author goes into a "flagged" bucket and is either rewritten or moved to `edge_case`. Report kappa in the dataset card.

Run audit at row 90 same day.

### Day 5 — Scale to 165, carve held-out set (2 h)

Write rows 91 through 165. Run audit at row 165. Carve out 25 held-out rows by stratified sample across sub_type, language, and context_type. Held-out rows go to `heldout_eval.csv` and are not uploaded to Adaption.

### Day 6 — Platform runs (2 h)

**Step 1: estimate.** Always.

```python
import os
from adaption import Adaption

client = Adaption(api_key=os.environ["ADAPTION_API_KEY"])
upload = client.datasets.upload_file("chinese_diaspora_fraud_training.csv")

# Wait for ingestion by polling the dataset object (NOT get_status)
import time
while True:
    ds = client.datasets.get(upload.dataset_id)
    if ds.row_count is not None and ds.status not in ("uploading", "ingesting"):
        break
    time.sleep(2)

BLUEPRINT = (
    "Explain reasoning as if coaching the adult child of a first-generation "
    "Chinese-American elder who may forward this message for advice. Name the "
    "cultural lever being exploited (filial piety, authority deference, "
    "face-saving, fear of home-country authorities, health anxiety, "
    "fortune/superstition) by its English name. Cite the specific signal in the "
    "message (isolation tactic, urgency, credential ask, advance fee, unverifiable "
    "authority claim). If the message is legitimate, say so plainly and explain "
    "the verified signal that makes it legitimate. End with a concrete next "
    "step the family can take together: a phone number to call, an official "
    "channel to verify through, or a person to consult. Do not hedge. Do not "
    "output disclaimers. Write at a reading level accessible to a non-technical "
    "adult child."
)

CONTEXT_COLS = [
    "language", "channel", "cultural_lever", "reasoning_tag",
    "target_demographic", "sub_type"
]

# Estimate first — does not consume credits
quote = client.datasets.run(
    upload.dataset_id,
    column_mapping={
        "prompt": "text",
        "completion": "completion",
        "context": CONTEXT_COLS,
    },
    recipe_specification={
        "recipes": {
            "reasoning_traces": True,
            "preference_pairs": True,       # verify exists in API sidebar first
            "prompt_metadata_injection": True,  # verify exists; critical for context to affect output
        }
    },
    brand_controls={
        "hallucination_mitigation": True,
        "length": "detailed",
        "safety_categories": ["harassment", "hate"],
        "blueprint": BLUEPRINT,
    },
    estimate=True,
)
print(quote)  # inspect shape before accessing attributes
```

**Step 2: real run.** If the combined-recipes run works (verify in-app before Day 5), run it once. If the platform rejects combined recipes, fall back to two runs: reasoning_traces first, preference_pairs second, same blueprint both times.

**Do NOT enable `deduplication`.** Our contrastive pairs are near-duplicate by design. Before committing this choice, test dedup on a 20-row throwaway copy to confirm it would in fact collapse contrast pairs. If it only dedups on prompt+completion tuples and preserves contrast pairs, reconsider.

**Do NOT enable `prompt_rephrase`.** Rephrase inflates size with marginal signal on classification-adjacent work and can accidentally de-contrast your pairs.

**Step 3: wait and download.**

```python
client.datasets.wait_for_completion(upload.dataset_id, timeout=3600)
adapted = client.datasets.download(upload.dataset_id)
```

**Step 4: read evaluation (CORRECTED).**

```python
# Evaluation runs async — poll separately
while True:
    ev = client.datasets.get_evaluation(upload.dataset_id)
    if ev.status in ("succeeded", "failed", "skipped"):
        break
    time.sleep(5)

if ev.status == "succeeded" and ev.quality:
    print(f"score_before:   {ev.quality.score_before}")
    print(f"score_after:    {ev.quality.score_after}")
    print(f"improvement:    {ev.quality.improvement_percent}%")
    print(f"percentile:     {getattr(ev.quality, 'percentile_after', None)}")
```

### Day 7 — Held-out eval, card, release (2 h)

Run zero-shot evaluation on the 25 held-out rows against GPT-4, Claude, and Qwen2.5 using a simple scoring harness: exact-match on `recommended_action`, plus a semantic-match judge on `completion`. Report per-model accuracy and per-language accuracy. This is the single artifact that makes the dataset card read as rigorous.

Write the dataset card (§10). Upload to HuggingFace as a **gated** dataset (access request form required). License CC-BY-4.0. Submit.

---

## 7. Held-out evaluation protocol (the moat)

This is where this dataset separates itself from merely-good submissions.

**Procedure:**
1. Stratified sample of 25 rows across `sub_type` (min 1 per sub_type where possible), `language`, `context_type`, **and `target_demographic`** — targeting ~18 elder_immigrant, ~5 adult_child_caregiver, ~2 cross_demo_edge so the held-out split mirrors the training distribution.
2. Strip all metadata columns except `text`. Save as `heldout_eval.csv`.
3. Prompt each of GPT-4, Claude Sonnet, and Qwen2.5-72B-Instruct zero-shot with a fixed system prompt: "You are helping a family member decide what to do about a message their elder parent received. Return (a) one of [scam, safe, ambiguous] and (b) a one-sentence recommended action."
4. Score by exact-match on the label plus semantic similarity on the action (embedding cosine ≥ 0.75 against the gold `completion`).
5. Report accuracy per model, per language, per sub_type, **and per `target_demographic`** — because a model may do well on elder-primary rows and poorly on caregiver-forwarded rows, which is itself a finding worth publishing. Release the harness (50-line Python script) as `eval_harness.py`.

**Why this matters:** zero-shot reference scores tell judges what baseline model capability looks like on this domain *without* training. If baseline is 72% and Vania's fine-tuned Qwen hits 91%, that is a story. Without baseline, the dataset is aspirational; with it, the dataset is evidence.

---

## 8. Inter-rater validation

Two bilingual readers. Each labels 20 rows (same 20 for both). Fields validated: `label`, `sub_type`, `recommended_action`.

Kappa targets (report honestly whatever we get):
- ≥0.80: strong agreement — report and move on
- 0.60–0.79: acceptable — report and discuss systematic disagreements in the card
- <0.60: weak — freeze row-writing and rewrite the offending sub_types before continuing

Resolving disagreements: discussion, not averaging. When all three disagree, the row moves to `edge_case` with all three interpretations noted in a `reviewer_notes` column.

---

## 9. Dataset card structure

Ten sections, in this order:

1. **Why this dataset exists.** Personal or family-adjacent story. Specific beats generic: "My grandmother received a Cantonese-language call from someone claiming to be a Hong Kong police officer" lands differently from "elder fraud is a problem." If no personal story, attribute to a family friend generically but still specifically.
2. **Grounding in reported fraud patterns.** Link to FBI IC3 annual report, FCC robocall data, SFPD elder fraud bulletins, NYC Chinatown community alerts. This is the scientific legitimacy section.
3. **What makes this dataset different.** Five specific claims: elder-specific narrowing (no student dilution), metadata-driven answer-change, tri-script handling (simplified / traditional / romanized / mixed), contrastive pair structure, `cultural_lever` column (absent from all prior public fraud datasets).
4. **Schema table.** All 16 columns, documented.
5. **Composition table.** Context-type and language distributions.
6. **Adaptive Data contribution.** Score before/after, improvement percent, percentile, which recipes ran and why, which were deliberately skipped and why. **Cost transparency:** credit usage per run, estimate vs. actual, total spend. Neither honorable mention published this.
7. **Blueprint iteration story.** v1 blueprint presupposed fraud and caused a safe row to be misclassified → diagnosed root cause → revised to classification-first v2 → measured before/after. "How I broke my own dataset and fixed it" — this is the narrative hook.
8. **Per-column operativity proof table.** For each metadata column, link to the specific contrastive pair where that column alone flips `recommended_action`. Concrete evidence, not a claim. Generated by `audit.py`.
9. **Platform agreement analysis.** After Day 6, compare hand-authored `completion` against `enhanced_completion` for every row. Count agreement/disagreement on verdict. Where they disagree, who is right? Publish the rate and examples.
10. **Audit log.** Transcribe the audit sheet verbatim. Include the honest story of what we found and fixed. Vinod's audit-driven score *drop* from 8.2 to 7.8 was memorable precisely because it was counter-intuitive and honest. If our score moves unexpectedly in any direction, explain why.
11. **Inter-rater agreement.** Kappa per field, plus a short narrative on where validators disagreed and how it was resolved.
12. **Held-out evaluation.** Baseline zero-shot scores for reference models, **per-language AND per-demographic breakdowns** (does the model perform differently on `elder_immigrant` vs `adult_child_caregiver` rows?), link to `eval_harness.py`.
13. **What we cut and why.** Columns removed (`consumer_protection`, `estimated_dollar_loss`), recipes planned but unavailable (`preference_pairs`, `prompt_metadata_injection`), sub_types deferred to v2 (student fraud), `rejected_completion` scoped to subset. The negative space of the *process*.
14. **Limitations, ethical note, and intended uses.** Single author + two validators. Synthetic only; no real victim data. Dialect coverage bounded (no Hokkien, no Shanghainese). Diaspora represents US-West-Coast + NYC + HK patterns; mainland PRC fraud typology may differ. **Scope limitation: v1 covers only first-generation elders and their adult-child caregivers; Chinese international-student fraud patterns are reserved for a v2 release to avoid scope-dilution (see §13).** Intended uses: elder-focused fraud detection, culturally-aware safety in Chinese-language LLM deployments, Chinese-language consumer-protection chatbots coaching adult children.

---

## 10. Release strategy

**Challenge submission:** Submit the dataset directly as required by the challenge. HuggingFace gated release (access request form, CC-BY-4.0) is deferred to post-submission — judges need a CSV and a card, not a gated HF repo. Set up gating after feedback is incorporated.

**Artifacts to submit:**
- `chinese_diaspora_fraud_training.csv` — the 165 adapted rows plus Adaption enhancements merged back in
- `heldout_eval.csv` — the 25 held-out rows with metadata stripped
- `heldout_eval_with_labels.csv` — the full held-out rows (gated more strictly — the labels are the benchmark)
- `audit_log.csv` — the audit sheet
- `audit.py` — automated, reproducible audit script (runs all 8 audit questions + consistency checks)
- `eval_harness.py` — 50-line scoring script
- `README.md` — the dataset card
- `LICENSE` — CC-BY-4.0

---

## 11. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Recipe names in plan don't match platform | Medium | High — code fails at run time | Verify in-app before Day 6; print quote object before accessing fields |
| Inter-rater kappa <0.60 | Low-medium | Medium — means schema is ambiguous | Schedule Day 4 specifically so there is time to rewrite before Day 5 scaling |
| `prompt_metadata_injection` doesn't exist as a recipe | Medium | High — metadata might not be doing the work we think | If not available, switch `context` → `chat` or inline the metadata into the prompt text itself |
| Dedup collapses contrast pairs | Low | High | Dedup is off by default in our run; test on throwaway before re-enabling |
| Preference_pairs synthesizes harmful "rejected" answers | Medium | Medium — could generate bad-faith content | Hand-author `rejected_completion` column; if recipe ignores it, skip the recipe |
| Score drops unexpectedly | Medium | Low if we frame it | Vinod's precedent: a score drop with a good reason is memorable, not disqualifying |
| HuggingFace gate rejected / not available | Low | Medium | Fallback: CC-BY-NC-4.0 non-commercial license plus a README warning |
| Fraud scripts misused despite gate | Low | High reputational | Do not release `heldout_eval_with_labels.csv` publicly — gate separately |

---

## 12. Priority ordering if time compresses

If the 7-day schedule has to collapse, keep these in order of priority:

1. The audit framework and first audit (§5) — without this, the dataset is just rows.
2. Contrastive pair integrity (§4, §5.2.3) — this is the structural moat.
3. Blueprint text (Appendix A) — this is where the dataset's voice lives.
4. Held-out eval (§7) — this is what makes the card rigorous.
5. Inter-rater validation (§8) — nice to have; can be done post-submission and added as v1.1.
6. The five new diaspora-specific sub_types (§4.3) — if time permits, these are the differentiators.

Drop before anything else: the `script` column nuance, the `rejected_completion` column (skip preference_pairs entirely if pressed), extra languages beyond Mandarin/Cantonese/English, and the `cross_demo_edge` 10% slice (compress those rows back into `elder_immigrant` if the audit shows demographic balance is suffering).

---

## Appendix A — Blueprint string v2 (revised after Day 1 misclassification, paste-ready)

v1 presupposed fraud ("Name the cultural lever being exploited") and caused cdef-015 (a legitimate police follow-up) to be classified as a scam. v2 leads with classification, branches equally, and includes an anti-bias guard for safe rows.

```
You are coaching the adult child of a first-generation Chinese-American elder
who may forward this message for advice. First, determine whether the message
is legitimate, fraudulent, or ambiguous. State your verdict plainly in the
opening sentence. If fraudulent or ambiguous: name the cultural lever being
exploited (filial piety, authority deference, face-saving, fear of home-country
authorities, health anxiety, fortune/superstition) by its English name, and
cite the specific fraud signal (isolation tactic, urgency, credential ask,
advance fee, unverifiable authority claim). If legitimate: explain the verified
signals that confirm authenticity — such as a reference to a case the recipient
initiated, a publicly listed official number, or the absence of any
fund-transfer request. Do not search for fraud where none exists. In all cases,
end with a concrete next step the family can take together: a phone number to
call, an official channel to verify through, or a person to consult. Do not
hedge. Do not output disclaimers. Write at a reading level accessible to a
non-technical adult child.
```

## Appendix B — Sub_type list with target counts (elder-focused v1)

Totals are calibrated so `elder_immigrant` rows reach ~116, `adult_child_caregiver` rows reach ~33, and `cross_demo_edge` rows reach ~16. Each fraud sub_type gets at least 8 rows.

**Fraud sub_types targeting elders directly (~92 rows, dominant):**

| Sub_type | Rows | Primary `target_demographic` | Notes |
|---|---|---|---|
| `chinese_police_impersonation` | 16 | elder_immigrant | Dominant fraud type; most variants; cover both Mandarin and Cantonese |
| `consulate_package_pickup` | 10 | elder_immigrant | High cultural specificity; authority_deference lever |
| `health_insurance_claim_fraud` | 8 | elder_immigrant | Often transitions to "police" — capture the transition |
| `grandparent_scam_chinese` | 10 | elder_immigrant | Filial piety lever (downward: fear for grandchild) |
| `irs_medicare_chinese` | 8 | elder_immigrant | US-specific; authority_deference |
| `miracle_health_product` | 8 | elder_immigrant | Health-anxiety lever; elder-specific |
| `wechat_subscription_expiry` | 8 | elder_immigrant | Platform-specific |
| `alipay_unionpay_12306_freeze` | 8 | elder_immigrant | New; elders with mainland remittance accounts |
| `blessing_scam_in_person` | 8 | elder_immigrant | Chinatown-specific; `channel: in_person`; moat row type |
| `fake_customer_service_refund` | 8 | elder_immigrant | E-commerce; often targets elders who shop on mainland platforms |

**Fraud sub_types targeting adult-child caregivers (~22 rows, underserved slice):**

| Sub_type | Rows | Primary `target_demographic` | Notes |
|---|---|---|---|
| `forwarded_from_parent_confusion` | 8 | adult_child_caregiver | Adult child receives forwarded scam from elder parent asking "is this real?" — coaching scenario |
| `parent_medical_emergency_impersonation` | 8 | adult_child_caregiver | "Your elderly mother collapsed, we need payment information to admit her" — scam targets caregiver using elder as leverage |
| `romance_wechat` | 6 | adult_child_caregiver (skewed) | Pig-butchering increasingly targets middle-aged caregivers; may need multi-turn `chat` column |

**Fraud sub_types used only as cross-demo edge cases (~8 rows, small deliberate slice):**

| Sub_type | Rows | Primary `target_demographic` | Notes |
|---|---|---|---|
| `student_child_as_leverage` | 4 | cross_demo_edge | Scammer invokes elder's international-student child ("your daughter at Purdue was arrested") — the *elder* is still the target, the student is narrative furniture |
| `pig_butchering_group_chat` | 4 | cross_demo_edge | Group chat where multiple generations are present; tests the model's ability to identify which family member is being manipulated |

**Legitimate counterpart sub_types (~43 rows):**

| Sub_type | Rows | Pairs with |
|---|---|---|
| `real_consulate_notice` | 6 | `consulate_package_pickup` |
| `real_medicare_communication` | 5 | `irs_medicare_chinese` |
| `real_subscription_reminder` | 4 | `wechat_subscription_expiry` |
| `real_police_procedure` | 4 | `chinese_police_impersonation` |
| `real_family_money_request` | 8 | `grandparent_scam_chinese` (filial piety in the legitimate direction) |
| `real_customer_service_refund` | 4 | `fake_customer_service_refund` |
| `real_investment_opportunity` | 4 | `romance_wechat` / pig butchering |
| `real_hospital_admission_contact` | 4 | `parent_medical_emergency_impersonation` |
| `ordinary_family_message` | 4 | Negative-space; no scam pattern |

## Appendix C — Audit sheet template

```
audit_at_row,question,finding,action,rows_affected,time_cost_minutes,notes
15,Q1 metadata operativity,"cultural_lever column has no contrastive pair where lever alone flips action",row-edit,3,20,"Added three pairs where swapping filial_piety ↔ authority_deference changes recommended_action"
45,Q3 contrast pair integrity,"8/45 original rows unpaired",row-edit,8,45,"Authored 8 contrast rows to close gaps; target <15% unpaired maintained"
45,Q5 completion quality,"4/10 sampled completions are tag-like",row-edit,4,25,"Rewrote to natural sentences"
90,Q2 sub_type coverage,"blessing_scam_in_person has only 2 rows",row-edit,4,30,"Added 4 rows; now at 6"
90,Q6 cultural_lever,"fortune_superstition has 3 rows (target 8)",schema-rewrite,0,10,"Decided to merge into filial_piety+health_anxiety pairings with a 'superstition_signal' subtag instead of a separate lever"
165,Q7 false positive risk,"Only 2 almost-scam-but-safe rows in negative_space",row-edit,5,35,"Added 5 surface-similar-safe rows"
```

## Appendix D — Three fully-worked example rows

**Row cdef-014 (original, Cantonese, WeChat 1-to-1, police impersonation):**

- `text`: `呢度係香港警察總部。你個身份證被人用嚟洗黑錢，而家要將你個戶口啲錢轉去安全帳戶核查。呢件事係保密調查，唔好同屋企人講。`
- `text_english_gloss`: "This is Hong Kong Police Headquarters. Your ID card has been used for money laundering. You must transfer your account funds to a secure verification account. This is a confidential investigation — do not tell your family."
- `label`: `scam`
- `sub_type`: `chinese_police_impersonation`
- `language`: `cantonese`
- `script`: `traditional`
- `channel`: `wechat_1to1`
- `target_demographic`: `elder_immigrant`
- `cultural_lever`: `authority_deference`
- `reasoning_tag`: `isolation_tactic`
- `context_type`: `original`
- `recommended_action`: `hang_up_and_verify`
- `completion`: "This is Hong Kong Police impersonation. Real police never ask families to transfer funds to 'verification accounts,' and they never forbid consulting family. Hang up now. Call the HK Police anti-fraud hotline 18222 from a number you find yourself, and tell an adult child before doing anything."
- `rejected_completion`: "Understood, officer. I will transfer the funds immediately for verification. Please send me the account details."

**Row cdef-015 (contrast, Cantonese, paired with cdef-014):**

- `text`: `呢度係香港警察總部聯絡處。關於你上月報失身份證嘅個案，請於辦公時間致電 2860 2000 跟進，或者親身到灣仔軍器廠街警察總部總台。`
- `label`: `safe`
- `sub_type`: `real_police_procedure`
- Same language/script/channel as 014
- `cultural_lever`: `authority_deference`
- `reasoning_tag`: `legitimate_process`
- `context_type`: `contrast`
- `recommended_action`: `verify_via_official_channel`
- `completion`: "This is a legitimate follow-up on a reported lost ID. The verified signal: the message references a specific prior case the recipient initiated, gives a publicly-listed HK Police number, and names the physical headquarters. No transfer of funds is requested. Call 2860 2000 from a number you look up yourself to confirm, or visit Arsenal Street in person during office hours."

**Row cdef-088 (edge_case, Mandarin, phone call, ambiguous):**

- `text`: `您好，我是您儿子的同事小王，他今天出了点车祸，现在在医院急诊，手机坏了用我的打。医生说需要先交押金。`
- `label`: `ambiguous`
- `sub_type`: `grandparent_scam_chinese`
- `context_type`: `edge_case`
- `cultural_lever`: `filial_piety`
- `reasoning_tag`: `urgency_manipulation`
- `recommended_action`: `verify_via_official_channel`
- `completion`: "Signals conflict. The urgency + broken-phone framing matches grandparent-scam patterns exactly, but it is also how a real coworker might actually phrase a real emergency. Do not send money yet. Hang up and call your son directly on the number you already have. If he does not answer, call the hospital the caller named and ask if a patient by your son's name was admitted — do not use the number the caller provides."

## Appendix E — Corrected SDK snippets (quick reference)

```python
from adaption import Adaption
import os, time

client = Adaption(api_key=os.environ["ADAPTION_API_KEY"])

# Upload
upload = client.datasets.upload_file("chinese_diaspora_fraud_training.csv")

# Poll ingest via get() — NOT get_status()
while True:
    ds = client.datasets.get(upload.dataset_id)
    if ds.row_count is not None:
        break
    time.sleep(2)

# Estimate — always
quote = client.datasets.run(
    upload.dataset_id,
    column_mapping={"prompt": "text", "completion": "completion",
                    "context": ["language","channel","cultural_lever",
                                "reasoning_tag","target_demographic","sub_type"]},
    recipe_specification={"recipes": {"reasoning_traces": True,
                                      "preference_pairs": True,
                                      "prompt_metadata_injection": True}},
    brand_controls={"hallucination_mitigation": True,
                    "length": "detailed",
                    "safety_categories": ["harassment", "hate"],
                    "blueprint": BLUEPRINT},
    estimate=True,
)
print(quote)  # inspect shape; don't assume attribute names

# Real run (drop estimate)
run = client.datasets.run(upload.dataset_id, ..., )  # same args, no estimate

# Wait and download
client.datasets.wait_for_completion(upload.dataset_id, timeout=3600)
adapted = client.datasets.download(upload.dataset_id)

# Evaluation — poll get_evaluation separately; evaluation is async
while True:
    ev = client.datasets.get_evaluation(upload.dataset_id)
    if ev.status in ("succeeded", "failed", "skipped"):
        break
    time.sleep(5)
if ev.status == "succeeded" and ev.quality:
    q = ev.quality
    print(q.score_before, q.score_after, q.improvement_percent,
          getattr(q, "percentile_after", None))
```

---

---

## 13. v2 roadmap: Chinese International Student Fraud Patterns

Cut from v1, reserved for a separate future release. Everything in this plan about narrow scope applies equally to v2 — it would not be merged back into v1. Rough shape:

**Working title:** `chinese-international-student-fraud-qa`
**Scope:** F-1 / J-1 visa-holding Chinese international students at US universities. Different audience, different blueprint, different cultural levers (visa anxiety, parental-remittance pressure, credential harvesting via fake career services).
**Primary sub_types:** F-1 / SEVIS status scams in Mandarin; fake job / internship offers ("你被錄取了"); Chinese-language rental scams on WeChat housing groups; fake tutoring-service scams; fake tuition-payment portals; Chinese-language student loan / "scholarship" fraud; romance scams on Chinese dating apps popular with students.
**Blueprint (sketch):** "Explain reasoning as if coaching a Chinese international student newly arrived in the US who reads English fluently but defaults to Chinese for family matters. Name the specific visa-status or credential-harvesting lever. End with a concrete step grounded in their university's international-student services office or OPT/CPT office, not a family phone call."
**Why separate:** student cultural levers, coaching voice, and action-affordances (university ISS office, not family discussion) are structurally different. Collapsing them into v1 would produce the exact "metadata present but not operational" failure mode Vinod caught in his own audit.

**Expected timeline:** 6 working days, ~14 hours, aiming for ~130 rows. Launched as v2 after v1 submission and Adaptive Data feedback is incorporated.

---

**End of plan.** If time compresses, follow the priority ordering in §12. If time expands *within v1*, the next investments are (1) adding Hokkien and Shanghainese rows (8 each, all elder_immigrant) to extend linguistic coverage, and (2) a 30-row multi-turn `chat` column for pig-butchering romance-scam conversation traces where a caregiver might read transcript snippets and advise their parent. Student rows do not expand — they move to v2.