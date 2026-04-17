# Best practices & academic literature for adaptive / instruction-tuning datasets

**Scope.** This document collects what the peer-reviewed literature (2018–2026) actually says about designing the kind of dataset we are building: a small, high-quality, narrow-domain instruction-tuning corpus with chain-of-thought reasoning traces, contrastive / counterfactual pairs, preference pairs, and culturally-specific multilingual content. Each section closes with a **Binding** paragraph that maps the finding to a concrete decision already in `implementation_plan.md` (or a decision we now need to add).

This is not a neutral literature review — it is a design review filter. Anything the literature supports is held. Anything the literature contradicts gets flagged as a risk we must address before the Day 6 real run.

---

## 0. Headline findings (read this; skip the rest if you must)

1. **Quality and diversity dominate quantity.** LIMA (1,000 curated examples beating RLHF'd DaVinci-003 in 65% of pairwise comparisons) and DEITA (6K–10K examples beating state-of-the-art trained on 10× more) are the strongest evidence we have that our ~190-row target is defensible *provided* the rows are genuinely diverse and audited. The risk is not that 190 is too few — the risk is that 190 becomes 190 near-duplicates.
2. **Contrastive / counterfactual pairs are a published method, not a stylistic choice.** Kaushik et al. (2019) and Gardner et al. (2020) both show that minimally-edited sibling examples (one scam, one legitimate, same surface features) measurably reduce spurious-correlation learning and expose 25%+ gaps in "saturated" models. Our legitimate-contrast-twin design is literature-aligned; we should cite these two papers in the dataset card.
3. **Reasoning traces should be *explanatory*, not stylistic.** Orca's "explanation tuning" finding is that students tend to imitate the *style* of teacher CoT without absorbing the *process*. The blueprint mitigates this by forcing every trace to name (a) the specific cultural lever and (b) the specific in-text signal — structural grounding the student cannot fake.
4. **Preference-pair quality beats preference-pair volume.** UltraFeedback and recent follow-ups find that 10% of the dataset, well-selected, drives 3–8% improvement; a too-large reward-gap between chosen and rejected can cause *overfitting* to the easy-to-reject case and unlearning of good-but-rejected responses. Our `rejected_completion` design — keeping the rejection plausible, not cartoonish — is correct for the literature.
5. **Behavioral / contrast-set evaluation is now standard.** CheckList (ACL 2020 best paper) and contrast sets are the dominant paradigm for evaluating beyond held-out accuracy. Our Day 5 held-out plan should produce per-sub_type, per-lever, per-language accuracy breakdowns — not a single aggregate number.
6. **Inter-rater reliability has specific published thresholds.** Krippendorff's α ≥ 0.80 = reliable; 0.67–0.79 = tentative; < 0.67 = unreliable (Krippendorff; Landis & Koch kappa ≥ 0.6 as a softer floor). We should pre-commit to one of these thresholds in the plan before running the Day 4 inter-rater session, not after.
7. **Dataset documentation is a standard, not a nice-to-have.** Gebru et al.'s Datasheets (57 questions, 7 sections) and Bender & Friedman's Data Statements are the de-facto standard for any dataset released through HuggingFace. The Day 7 dataset card should follow one of these schemas explicitly, not a bespoke structure.

---

## 1. Dataset documentation standards

**Datasheets for Datasets** (Gebru, Morgenstern, Vecchione, Vaughan, Wallach, Daumé, Crawford; *Communications of the ACM*, 2021; arXiv 1803.09010) propose that every dataset ship with a 57-question datasheet across seven sections: Motivation, Composition, Collection Process, Preprocessing/Cleaning/Labeling, Uses, Distribution, Maintenance. The explicit goals are informed consent for downstream users and forcing creators to notice problems (e.g., who was not represented, what the labeling instructions were, what should *not* be done with the data).

**Data Statements for NLP** (Bender & Friedman; *TACL* 2018, updated to v2 in 2021 with a Tech Policy Lab writing guide) are the NLP-specific counterpart. They emphasize curation rationale, language variety, speaker demographics, annotator demographics, speech situation, and text characteristics. Data Statements v2 (2021) is more actionable and has a schema / writing guide published by the UW Tech Policy Lab.

**Model Cards for Model Reporting** (Mitchell et al., FAccT 2019) extends the idea to trained models — intended use, out-of-scope use, performance by subgroup, ethical considerations. Not directly relevant to the *dataset* artifact but relevant if Adaption Labs releases a fine-tuned model on top of our data.

**Binding.** The Day 7 dataset card must follow the Datasheets for Datasets structure *verbatim* (7 sections, 57 questions — answer or explicitly skip with justification). We will additionally include a Data Statements v2–style block on language variety, annotator demographics (including the two Day 4 bilingual validators), and speech situation (WeChat 1:1, phone call, in-person elder check-in, etc.). This is a concrete update to §7 Day 7 / Appendix C of `implementation_plan.md`: rename the "Dataset card" section to "Datasheet + Data Statement" and inline the 57-question checklist.

---

## 2. Small-dataset instruction tuning — quality > quantity

**LIMA: Less Is More for Alignment** (Zhou, Liu, Xu et al.; arXiv 2305.11206; NeurIPS 2023). Fine-tuning LLaMA-65B on 1,000 *manually curated* prompt-response pairs — no RLHF, no preference data — matches or beats GPT-4 in 43% of pairwise human evaluations and beats Bard in 58%. The paper's central claim: "almost all knowledge in large language models is learned during pretraining, and only limited instruction tuning data is necessary to teach models to produce high-quality output." The curation criteria the LIMA authors applied are the operative detail for us:

- Uniform response style (all responses feel like they came from the same thoughtful writer).
- Diverse prompts across topics.
- Long, substantive responses where warranted (median LIMA response length is ~800 tokens).
- Manual authorship or heavy human editing for the top-curated subset.

**DEITA: Data-Efficient Instruction Tuning for Alignment** (Liu et al., ICLR 2024; arXiv 2312.15685). Formalizes LIMA's intuition into three measurable axes: **complexity**, **quality**, and **diversity**. DEITA shows 6K–10K selected examples beating state-of-the-art models trained on 10× more. The selection procedure:

1. Score each candidate on complexity (via Evol-Instruct variants) and quality (via GPT-4 rating on a rubric).
2. Compute a combined score = complexity × quality.
3. Greedily select by descending score, skipping any candidate whose embedding is within a cosine threshold of an already-selected example (this is the diversity term).

**Superfiltering** (Li et al., ACL 2024) shows that a *small* model can do the quality filtering for a large model's training data, which means the "have GPT-4 rate each row" step in DEITA is not strictly necessary. For our hand-authored dataset the point is orthogonal, but it validates that lightweight quality proxies work.

**The Flan Collection** (Longpre et al., ICML 2023; arXiv 2301.13688) is the counter-evidence — at *pretraining-to-instruction-tuning* scale, task diversity and template diversity matter more than total row count, and mixing zero-shot + few-shot + CoT prompt formats gives a 2%+ boost across evaluations. Their finding that **task balancing and enrichment are overlooked but critical** is the operative lesson for our Appendix B sub_type counts.

**Binding.** Three direct consequences for `chinese-american-elder-fraud-qa`:

1. **LIMA-style author discipline.** Every row should read like it was written by the same calm, informed coach — not by a rotation of ghost-writers with different registers. The blueprint enforces this; we should re-read every 30-row batch end-to-end on Day 2/3 to catch voice drift.
2. **DEITA-style diversity audit.** Before finalizing, compute pairwise embedding similarity on the `text` column (sentence-transformers paraphrase-multilingual model). Flag any pair with cosine > 0.85 for review. Add this to Appendix C audit sheet as question Q9.
3. **Flan-style balance audit.** Appendix B sub_type floors (≥ 8 per sub_type) are the right instinct. Add an explicit check that no sub_type × language cell has fewer than 3 rows — this is the task-balancing analog Longpre et al. demonstrate matters.

---

## 3. Reasoning traces and CoT distillation

**Orca: Progressive Learning from Complex Explanation Traces of GPT-4** (Mukherjee, Mitra et al.; Microsoft Research; arXiv 2306.02707). The load-bearing finding: "student models tend to learn to imitate the style, but not the reasoning process of LFMs." Orca's fix is "explanation tuning" — augment each prompt with an explicit instruction to generate a detailed step-by-step reasoning trace, and then fine-tune on those trace-annotated pairs. Orca-13B beats Vicuna-13B by 100%+ on Big-Bench Hard reasoning and 42% on AGIEval.

**Orca 2** (Mitra et al., 2023) adds *reasoning technique selection* — teaching the student which reasoning strategy (direct answer, step-by-step, explain-then-answer, recall-then-reason) is appropriate for which prompt type. For our fraud dataset, the closest analog is the `reasoning_tag` column (`isolation_tactic`, `urgency_manipulation`, `advance_fee`, etc.) — we're essentially giving the reasoning_traces recipe an index over which lever to invoke where.

**STaR: Self-Taught Reasoner** (Zelikman, Wu, Mu, Goodman; arXiv 2203.14465; NeurIPS 2022). Different setting — automated rationale bootstrapping where the model generates rationales, keeps the ones that yield correct answers, and fine-tunes on those. STaR's specific contribution we *can* borrow is **rationalization**: for items where the initial rationale is wrong, regenerate the rationale *given* the correct answer, then train on that corrected rationale. For our hand-authored rows this is closer to an authoring discipline than an automation: when a draft `completion` feels weak, hold the `recommended_action` fixed and rewrite the reasoning to make the action feel inevitable.

**Binding.** Two direct consequences:

1. **The blueprint's structural requirements are load-bearing, not decorative.** Orca's style-vs-process distinction is precisely why the blueprint says "name the cultural lever by its English name" and "cite the specific signal in the message." Without those two mandatory structural elements, the reasoning_traces recipe will produce fluent-sounding rationales that don't transfer.
2. **Our `reasoning_tag` column is an Orca-2 analog.** Include this framing in the dataset card: the `reasoning_tag` is not metadata for slicing — it is a supervision signal for *which reasoning strategy* applies to each row. This is publishable framing.

---

## 4. Preference pairs and DPO

**Direct Preference Optimization** (Rafailov, Sharma, Mitchell, Manning, Ermon, Finn; NeurIPS 2023; arXiv 2305.18290). DPO reformulates RLHF as a classification problem: given (prompt, chosen, rejected), train the model to assign higher log-probability to chosen than rejected, without sampling, without an explicit reward model, without PPO. The key structural implication for dataset design: **the chosen and rejected must share the same prompt**. You cannot pair a chosen from one prompt with a rejected from another.

**UltraFeedback** (Cui et al., 2023; arXiv 2310.01377) is the canonical high-quality preference dataset — 64K prompts, each scored by GPT-4 on four axes (instruction-following, truthfulness, honesty, helpfulness), binarized into chosen/rejected. The ultrafeedback-binarized variant is what most open DPO training uses.

**Preference-pair quality findings (2024–2025):**

- "Less is More: Improving LLM Alignment via Preference Data Selection" (Feb 2025; arXiv 2502.14560) shows 10% of UltraFeedback — well-selected — drives 3–8% gains across AlpacaEval2.
- A key pathology: "striving to maximize the implicit reward gap between the chosen and the slightly inferior rejected responses can cause overfitting and unnecessary unlearning of the high-quality rejected responses." Translation: if the rejected is *obviously* bad (e.g., off-topic gibberish), DPO gains very little; it just learns "not gibberish."
- "Dataset Cartography for LLM Alignment" (arXiv 2505.23114) extends the classic dataset cartography approach to preference data — mapping each pair's "easy/ambiguous/hard" classification and showing that ambiguous pairs are the highest-value training signal.

**Binding.** Three consequences for the `rejected_completion` column (Appendix B / Appendix D):

1. **Rejected must be *plausible-wrong*, not *obviously wrong*.** For `cdef-014` (Cantonese police scam) the current rejected — "Understood, officer. I will transfer the funds immediately..." — is on the cartoonish edge of this. Consider a second variant where the rejected is "a well-meaning but hedged response that fails to tell the elder to hang up" — that's a harder, more valuable signal.
2. **Same prompt constraint is already met** in our schema (both chosen and rejected attach to the same `text` field). Good.
3. **Coverage need not be 100%.** The literature supports authoring high-quality `rejected_completion` for the 20–30% of rows where there is a genuine failure mode we want to train against — not all 190. Update Appendix B: target ~40–60 preference pairs total, concentrated on the contrast-twin scam rows and the ambiguous edge cases.

---

## 5. Contrast sets and counterfactually-augmented data

This section is the most directly load-bearing for our design, because our "every scam row has a legitimate contrast twin" rule is a counterfactual-augmentation scheme with a published track record.

**Learning the Difference that Makes a Difference with Counterfactually-Augmented Data** (Kaushik, Hovy, Lipton; ICLR 2020; arXiv 1909.12434). For IMDb sentiment and SNLI: ask human annotators to *minimally* edit each example to flip the label. Train on originals + counterfactuals. Classifiers trained on originals alone collapsed on the counterfactual test set; classifiers trained on the combined data reached 92% on both. The mechanism: minimal-edit counterfactuals isolate the causally relevant features and break the spurious ones.

**Evaluating Models' Local Decision Boundaries via Contrast Sets** (Gardner et al., Findings of EMNLP 2020; arXiv 2004.02709). Same intuition applied to *evaluation*: dataset creators manually perturb test instances to create small, locally-meaningful contrast sets. Ten diverse NLP datasets saw model performance drop up to 25 points on their contrast sets compared to the original test set. The conclusion: **standard held-out accuracy overestimates true capability; contrast sets reveal the ceiling**.

**Follow-up caveats.** "An Investigation of the (In)effectiveness of Counterfactually-Augmented Data" (ACL 2022) finds that CAD helps only when the counterfactual edits genuinely flip the causal feature — if the edit is shallow, gains evaporate. "Unlock the Potential of Counterfactually-Augmented Data" (arXiv 2310.06666) proposes methods to ensure edits are substantive, not surface-level.

**Binding.** Four consequences for `chinese-american-elder-fraud-qa`:

1. **Our contrast-twin design is literature-backed; cite Kaushik et al. and Gardner et al. in the Day 7 dataset card.** This reframes the twin column from "nice-to-have for realism" to "published de-biasing method."
2. **The "minimal edit" discipline matters.** Going back to `cdef-014` vs `cdef-015`: the scam says HK Police wants money transferred; the legitimate says HK Police wants a callback to a listed number about a reported lost ID. Both are "HK Police messages in traditional Chinese on WeChat." The minimal-edit distance is *high* here — the counterfactual changes the entire pragmatic frame. That's fine for CheckList-style behavioral tests but violates the strict Kaushik et al. minimal-edit rule. Consider adding a second, *tighter* contrast pair per sub_type — same caller, same request, but one with a verifiable reference number and one without. Add this to Appendix B as a row-authoring note.
3. **Reserve contrast rows for the test split, not the train split, if we have a choice.** Gardner et al.'s contrast sets are held out. If we mix twins into training, we train the model to classify scams vs legitimate by surface features; if we hold twins for evaluation, the twins become a capability probe.
4. **`context_type` column already captures this.** `original` vs `contrast` vs `edge_case`. Make sure the Day 5 evaluation reports per-`context_type` accuracy separately — contrasts are the real capability test.

---

## 6. Behavioral testing and held-out evaluation design

**Beyond Accuracy: Behavioral Testing of NLP Models with CheckList** (Ribeiro, Wu, Guestrin, Singh; ACL 2020 best paper; arXiv 2005.04118). CheckList provides three test types:

- **Minimum Functionality Tests (MFT)** — does the model get *any* example of capability X right? E.g., "Does the model correctly flag a generic authority-impersonation with a money-transfer request?"
- **Invariance (INV)** — does the model output stay the same under label-preserving perturbations? E.g., "Does switching Cantonese → Mandarin preserve the scam classification?"
- **Directional Expectation (DIR)** — does the output shift in the expected direction under a label-changing perturbation? E.g., "Does adding 'a publicly-listed phone number to call back' shift the output from 'scam' to 'legitimate'?"

In their user study, NLP practitioners with CheckList found ~3× more bugs than without.

**HELM: Holistic Evaluation of Language Models** (Liang et al., Stanford CRFM; arXiv 2211.09110). Canonical argument that benchmarks should report accuracy *plus* calibration, robustness, fairness, bias, toxicity, and efficiency — and that these should be reported *per-scenario*, not aggregated. For our dataset, the scenario analogs are `sub_type`, `language`, `context_type`, `target_demographic`.

**Held-out test set design consensus (2024–2025):**

- Stratify the held-out set along every dimension you care about evaluating (Longpre, HELM, CheckList all agree).
- Held-out must be genuinely unseen — not peeked at during authoring.
- Report per-strata metrics alongside the aggregate.

**Binding.** Day 5 evaluation protocol update:

1. **Stratified held-out.** ~15% of rows held out, stratified across {sub_type × language × context_type × target_demographic}. Sampling rule: for each cell with ≥ 3 rows, sample 1 for held-out; for cells with ≤ 2 rows, keep in train to preserve coverage. This goes into §6 Day 5.
2. **Report per-strata breakdowns in the dataset card**, not just an aggregate Adaption evaluation score. Specifically: per-`sub_type` accuracy on scam/legitimate/ambiguous, per-`language` accuracy, per-`cultural_lever` accuracy.
3. **Author explicit MFT / INV / DIR test cases as a sidecar test file** (`checklist_tests.csv`). Five to ten of each test type, drawing on existing rows. This is an *additional* artifact, not a replacement for held-out eval. It becomes a differentiator for the submission: very few Uncharted Data entries will ship a behavioral test suite.

---

## 7. Inter-rater reliability: published thresholds

**Krippendorff's α** (Krippendorff, 2004; Hayes & Krippendorff, 2007). Thresholds in wide use:

- α ≥ 0.80 — reliable; can draw conclusions from the rated data.
- 0.67 ≤ α < 0.80 — tentative; conclusions should be hedged.
- α < 0.67 — unreliable; should not publish conclusions without re-annotation.

These are the Krippendorff thresholds from *Content Analysis: An Introduction to Its Methodology*, widely cited (thousands of citations in NLP alone).

**Cohen's κ** (Cohen, 1960) is the older, more common-knowledge metric. Landis & Koch (1977) thresholds:

- κ < 0.20 poor, 0.21–0.40 fair, 0.41–0.60 moderate, 0.61–0.80 substantial, 0.81–1.00 almost perfect.

**Which to use.** Cohen's κ is appropriate for 2 annotators on a nominal label. Krippendorff's α handles: any number of annotators; nominal, ordinal, interval, or ratio data; missing ratings; and is the recommended metric for modern NLP annotation projects.

**Subjective tasks caveat.** Recent work (Cross-replication Reliability, ACL 2021) argues that for genuinely subjective tasks (e.g., toxicity, humor), absolute α thresholds are too strict and replication-based approaches are better. Fraud classification is less subjective than toxicity, so absolute α thresholds apply here.

**Binding.** Day 4 inter-rater session:

1. **Pre-commit to α ≥ 0.75 as pass, 0.67–0.74 as hedge-and-iterate, < 0.67 as re-author.** Write this into §6 Day 4 *before* running the session. Post-hoc threshold setting is the canonical bad practice.
2. **Two annotators are enough for a 30-row pilot** (Cohen's κ works). For the full 190-row validation — if we do one — Krippendorff's α with 3 annotators is better, but the cost may not be worth it at our scale.
3. **Rate on `label` (scam / safe / ambiguous) first, then on `cultural_lever` as a secondary agreement check.** The cultural_lever label is fuzzier and will legitimately show lower α.
4. **Dataset card reports α with 95% bootstrap CI** (not a single point estimate). Scripts for this are in `krippendorff` Python package on PyPI.

---

## 8. Culturally-grounded and multilingual dataset design

**Language (Technology) is Power: A Critical Survey of "Bias" in NLP** (Blodgett, Barocas, Daumé, Wallach; ACL 2020). Argues that "bias" work in NLP is often under-theorized and culturally naive; recommends (a) explicit theorizing about what harm the dataset might cause, (b) collaboration with affected communities, (c) resisting the "deficit" framing of non-dominant language varieties.

**Recent multilingual-cultural work (2025–2026):**

- *Grounding Multilingual Multimodal LLMs With Cultural Knowledge* (EMNLP 2025, arXiv 2508.07414) — multilingual capability and cultural competence come apart. Training on many languages does not yield cultural competence.
- *Toward Culturally Grounded NLP* (arXiv 2603.26013, 2026) — proposes a framework where cultural grounding requires (a) community co-authorship, (b) explicit cultural-dimension annotation, (c) culture-specific evaluation.
- *Opportunities and Challenges of LLMs for Low-Resource Languages* (arXiv 2412.04497) — the low-resource NLP canonical survey; emphasizes community review, synthetic augmentation, and back-translation for data scarcity.

**For our specific population — first-generation Chinese-American elders.** This is not low-resource in the classical sense (Mandarin and Cantonese are both well-resourced), but it *is* culturally low-resource: the specific speech register (WeChat-vernacular traditional-character Cantonese from an elder recipient's frame) is not well represented in any open corpus I am aware of. Blodgett et al.'s community-collaboration recommendation is the load-bearing one: the two bilingual validators we engage on Day 4 are not just QA; they are co-authors of the cultural register.

**Binding.** Four consequences:

1. **Annotator demographics block in the data statement.** Explicit: who are the two bilingual validators (age, generation in US, native dialect, relationship to the target community)? Do not anonymize them to the point of uselessness.
2. **Acknowledge the register gap.** The dataset card should state plainly: this dataset captures a specific WeChat / phone-call / in-person register as experienced by first-generation Chinese-American elders aged ~60+. It does not claim to represent Mandarin or Cantonese "as a whole."
3. **Cite Blodgett et al.** in the dataset card's "Ethical considerations" section. Specifically the "avoid deficit framing" point — we are *not* claiming that our target population is uniquely gullible; we are claiming that specific cultural levers are systematically exploited in published fraud patterns.
4. **v2 scope note.** Our v2 roadmap (international students) should explicitly follow the same cultural-grounding protocol — not generalize from the elder dataset. This prevents the Vinod-style "one schema covers everything" audit failure mode.

---

## 9. What the literature does NOT give clear guidance on

Honest gaps. These are decisions we have to make without a peer-reviewed answer:

1. **Optimal ratio of original to contrast rows.** Kaushik et al. used roughly 1:1. Gardner et al.'s contrast sets were eval-only. No consensus for training mixes. Our current 2:1 original:contrast instinct is defensible but unpublished; we should note this in the dataset card as a design choice, not a validated ratio.
2. **How many preference pairs for a ~190-row dataset.** UltraFeedback is at 64K. LIMA had zero. DEITA was SFT-only. There is no clear "what fraction should be preference-paired" answer at our scale. We are going with ~25% (40–60 of 190) based on the "selected ambiguous / contrast rows" heuristic from §4; flag this as a judgement call.
3. **How much to invest in synthetic augmentation.** The 2024–2025 scaling-laws-for-synthetic-data work (arXiv 2503.19551) warns about distribution collapse when you iteratively fine-tune on your own outputs. For a 190-row hand-authored dataset, we are *not* doing iterative synthetic augmentation — good — but if Adaption's `reasoning_traces` recipe adds paraphrased or rewritten text, we should inspect what it produces (Day 1 `06_adapted_output.*`) and report.
4. **Pre-registration.** The clinical-trials / reproducibility literature strongly supports pre-registering analysis plans. There is no equivalent standard for dataset release. We should publish the implementation plan + decision log as a companion doc on the HuggingFace release page. This is a cheap win.

---

## 10. Implementation-plan crosswalk

One-line bindings of literature to specific plan items. Use this as the audit checklist before the Day 7 release.

| Literature finding | Plan item | Status |
|---|---|---|
| Datasheets 7-section structure | §7 Day 7 / Appendix C → rename to "Datasheet + Data Statement" | **needs update** |
| LIMA quality-over-quantity | §4 schema, §5 ~190 target | already aligned |
| DEITA diversity audit (embedding similarity) | Appendix C, add audit Q9 | **needs update** |
| Flan task-balance audit | Appendix B, add sub_type × language floor | **needs update** |
| Orca style-vs-process distinction | Appendix A blueprint (already structural) | already aligned |
| Orca-2 reasoning-strategy selection | `reasoning_tag` column | already aligned; add framing note |
| DPO same-prompt constraint | `rejected_completion` schema | already aligned |
| UltraFeedback plausible-wrong rejections | Appendix D row cdef-014 rejected | **needs update** (cartoonish) |
| Preference-pair coverage not 100% | §4/Appendix B | **needs update** — set 40–60 pairs target |
| Kaushik counterfactual augmentation | `context_type` contrast rows | already aligned; add citation |
| Gardner contrast sets for eval | Day 5 held-out protocol | **needs update** — hold contrasts out |
| CheckList MFT/INV/DIR tests | Day 5, add sidecar `checklist_tests.csv` | **needs update** |
| HELM per-scenario reporting | Dataset card metrics section | **needs update** — per-strata breakdown |
| Krippendorff α ≥ 0.80 (hedge 0.67) | Day 4 IRR protocol | **needs update** — pre-commit threshold |
| Blodgett community-collaboration | Validator acknowledgment in data statement | **needs update** |
| Register-gap disclosure | Dataset card "intended use" | **needs update** |

Eleven of the sixteen bindings require an update to the implementation plan before the Day 6 real run. Most of these are small — a paragraph here, a new audit question there. The largest single update is consolidating the Day 7 artifact into a proper Datasheet + Data Statement with the full 57-question Gebru checklist answered.

---

## 11. References

Academic / standards papers cited above, in the order they appear. All links verified accessible on the open web as of April 2026.

- Gebru, T., Morgenstern, J., Vecchione, B., Vaughan, J. W., Wallach, H., Daumé III, H., & Crawford, K. (2021). *Datasheets for Datasets.* Communications of the ACM. [arXiv 1803.09010](https://arxiv.org/abs/1803.09010) · [CACM](https://dl.acm.org/doi/10.1145/3458723)
- Bender, E. M., & Friedman, B. (2018). *Data Statements for Natural Language Processing.* TACL 6, 587–604. [ACL Anthology](https://aclanthology.org/Q18-1041/) · [Tech Policy Lab writing guide v2](https://techpolicylab.uw.edu/wp-content/uploads/2021/10/Data_Statements_Guide_V2.pdf)
- Mitchell, M. et al. (2019). *Model Cards for Model Reporting.* FAccT.
- Zhou, C., Liu, P., Xu, P. et al. (2023). *LIMA: Less Is More for Alignment.* NeurIPS. [arXiv 2305.11206](https://arxiv.org/abs/2305.11206)
- Liu, W. et al. (2024). *What Makes Good Data for Alignment? A Comprehensive Study of Automatic Data Selection in Instruction Tuning (DEITA).* ICLR. [arXiv 2312.15685](https://arxiv.org/abs/2312.15685)
- Li, M. et al. (2024). *Superfiltering: Weak-to-Strong Data Filtering for Fast Instruction-Tuning.* ACL.
- Longpre, S. et al. (2023). *The Flan Collection: Designing Data and Methods for Effective Instruction Tuning.* ICML. [arXiv 2301.13688](https://arxiv.org/abs/2301.13688)
- Mukherjee, S., Mitra, A. et al. (2023). *Orca: Progressive Learning from Complex Explanation Traces of GPT-4.* Microsoft Research. [arXiv 2306.02707](https://arxiv.org/abs/2306.02707)
- Mitra, A. et al. (2023). *Orca 2: Teaching Small Language Models How to Reason.*
- Zelikman, E., Wu, Y., Mu, J., Goodman, N. D. (2022). *STaR: Bootstrapping Reasoning With Reasoning.* NeurIPS. [arXiv 2203.14465](https://arxiv.org/abs/2203.14465)
- Rafailov, R., Sharma, A., Mitchell, E., Manning, C. D., Ermon, S., Finn, C. (2023). *Direct Preference Optimization: Your Language Model is Secretly a Reward Model.* NeurIPS. [arXiv 2305.18290](https://arxiv.org/abs/2305.18290)
- Cui, G. et al. (2023). *UltraFeedback: Boosting Language Models with High-quality Feedback.* [arXiv 2310.01377](https://arxiv.org/abs/2310.01377)
- *Less is More: Improving LLM Alignment via Preference Data Selection.* (2025). [arXiv 2502.14560](https://arxiv.org/abs/2502.14560)
- *Dataset Cartography for Large Language Model Alignment.* (2025). [arXiv 2505.23114](https://arxiv.org/abs/2505.23114)
- Kaushik, D., Hovy, E., Lipton, Z. C. (2020). *Learning the Difference that Makes a Difference with Counterfactually-Augmented Data.* ICLR. [arXiv 1909.12434](https://arxiv.org/abs/1909.12434)
- Gardner, M. et al. (2020). *Evaluating Models' Local Decision Boundaries via Contrast Sets.* Findings of EMNLP. [arXiv 2004.02709](https://arxiv.org/abs/2004.02709)
- Ribeiro, M. T., Wu, T., Guestrin, C., Singh, S. (2020). *Beyond Accuracy: Behavioral Testing of NLP Models with CheckList.* ACL (best paper). [arXiv 2005.04118](https://arxiv.org/abs/2005.04118)
- Liang, P. et al. (2022). *Holistic Evaluation of Language Models (HELM).* [arXiv 2211.09110](https://arxiv.org/abs/2211.09110) · [HELM site](https://crfm.stanford.edu/helm/)
- Krippendorff, K. (2004). *Content Analysis: An Introduction to Its Methodology.* Sage. Threshold guidance: [k-alpha.org methodological notes](https://www.k-alpha.org/methodological-notes)
- Cohen, J. (1960). *A Coefficient of Agreement for Nominal Scales.* Educational and Psychological Measurement.
- Landis, J. R., & Koch, G. G. (1977). *The Measurement of Observer Agreement for Categorical Data.* Biometrics.
- Wong, K. et al. (2021). *Cross-replication Reliability: An Empirical Approach to Interpreting Inter-rater Reliability.* ACL. [ACL Anthology](https://aclanthology.org/2021.acl-long.548/)
- Blodgett, S. L., Barocas, S., Daumé III, H., Wallach, H. (2020). *Language (Technology) is Power: A Critical Survey of "Bias" in NLP.* ACL.
- *Grounding Multilingual Multimodal LLMs With Cultural Knowledge.* (2025). EMNLP. [arXiv 2508.07414](https://arxiv.org/abs/2508.07414)
- *Toward Culturally Grounded Natural Language Processing.* (2026). [arXiv 2603.26013](https://arxiv.org/abs/2603.26013)
- *Opportunities and Challenges of Large Language Models for Low-Resource Languages.* (2024). [arXiv 2412.04497](https://arxiv.org/abs/2412.04497)
- *Scaling Laws of Synthetic Data for Language Models.* (2025). [arXiv 2503.19551](https://arxiv.org/abs/2503.19551)

---

## 12. How this document feeds the next six days

- **Day 1 (today).** No changes needed — the dry-run experiment is about SDK mechanics, not row-authoring policy. Run `day1_dryrun.py` and inspect `day1_artifacts/`.
- **Day 2 (row authoring begins).** Before writing the first 30 rows, apply the 11 "needs update" items from §10 to `implementation_plan.md`. The biggest one is restructuring Appendix C (audit sheet) to add questions Q9 (embedding-similarity diversity) and Q10 (sub_type × language floor).
- **Day 3 (row authoring continues).** Apply LIMA voice-uniformity discipline: re-read every 30-row batch end-to-end before moving on. Flag voice drift; rewrite.
- **Day 4 (inter-rater session).** Pre-commit to α ≥ 0.75. Use the two validators as both annotators *and* cultural-register co-authors (Blodgett framing). Document them properly in the data statement.
- **Day 5 (held-out eval design).** Stratify held-out across sub_type × language × context_type × target_demographic. Hold contrast rows out. Author `checklist_tests.csv` sidecar with ≥ 5 each of MFT/INV/DIR tests.
- **Day 6 (Adaption run).** Apply. No literature-driven changes to the SDK call beyond what's already in Appendix E.
- **Day 7 (dataset card).** Write the card as a proper Datasheet + Data Statement. Cite Kaushik, Gardner, Ribeiro, Krippendorff, Blodgett explicitly. Report per-strata evaluation breakdowns. Include the pre-committed α threshold and the achieved value with 95% CI.

This is the research-to-plan binding. When in doubt on Day 6, reread §0 (headline findings) — those are the six claims we are betting the submission on.