#!/usr/bin/env python3
"""
Completion quality scorer for chinese-american-elder-fraud-qa.

Scores each row's completion on multiple quality dimensions to surface
the likely low-scorers dragging down the platform's completion_quality
metric (9.4th percentile, min=1, std=2.70).

Outputs:
  - completion_scores.csv  (all rows with per-dimension scores, sorted worst-first)
  - completion_report.txt  (summary + worst offenders)

Usage:
    python score_completions.py training_rows.csv
    python score_completions.py runs/run_002/06_adapted_output.csv --column enhanced_completion
"""

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path


# =====================================================================
# SCORING DIMENSIONS
# =====================================================================

def score_length(text, label):
    """Score based on word count. Coaching responses should be substantial."""
    if not text:
        return 0, "empty"

    words = len(text.split())
    chars = len(text)

    # Chinese text has fewer "words" by whitespace split but more chars
    # Use a hybrid: max of word-based and char-based scoring
    if chars > 500 and words < 30:
        # Likely Chinese-heavy text — score on chars
        effective_length = chars / 4  # rough char-to-word equiv for Chinese
    else:
        effective_length = words

    if effective_length < 15:
        return 1, f"very short ({words}w / {chars}c)"
    elif effective_length < 30:
        return 3, f"short ({words}w / {chars}c)"
    elif effective_length < 50:
        return 5, f"minimal ({words}w / {chars}c)"
    elif effective_length < 80:
        return 7, f"adequate ({words}w / {chars}c)"
    elif effective_length < 150:
        return 9, f"good ({words}w / {chars}c)"
    else:
        return 10, f"detailed ({words}w / {chars}c)"


def score_specificity(text):
    """Score based on presence of specific, actionable details."""
    if not text:
        return 0, "empty"

    signals = {
        "phone_number": bool(re.search(r"\d{3}[-.)]\d{3}[-.)]\d{4}", text)),
        "url_or_domain": bool(re.search(r"https?://|\.gov|\.org|\.com|\.ca\.gov", text, re.IGNORECASE)),
        "agency_name": bool(re.search(
            r"FTC|FBI|IC3|USCIS|APS|Medicare|Medicaid|Social Security|IRS|"
            r"police|district attorney|county|SFPD|NYPD|"
            r"联邦贸易委员会|移民局|社会安全局|警察局",
            text, re.IGNORECASE
        )),
        "dollar_amount": bool(re.search(r"\$[\d,]+|\d+美[元金]|\d+块", text)),
        "legal_reference": bool(re.search(
            r"EMTALA|Anti-Telecom|CFPB|Cal\. ?Bar|calbar|"
            r"Title \d|Section \d|USC|CFR",
            text, re.IGNORECASE
        )),
        "specific_procedure": bool(re.search(
            r"credit freeze|fraud alert|identity theft report|"
            r"file a (report|complaint)|call.{0,20}(number|hotline)|"
            r"冻结|报警|投诉|举报",
            text, re.IGNORECASE
        )),
    }

    count = sum(signals.values())
    present = [k for k, v in signals.items() if v]

    if count == 0:
        return 2, "no specific details"
    elif count == 1:
        return 5, f"1 detail: {present}"
    elif count == 2:
        return 7, f"2 details: {present}"
    elif count == 3:
        return 9, f"3 details: {present}"
    else:
        return 10, f"{count} details: {present}"


def score_structure(text):
    """Score based on structural quality — sentences, paragraphs, coherence markers."""
    if not text:
        return 0, "empty"

    # Count sentences (English and Chinese)
    en_sentences = len(re.findall(r'[.!?]\s', text))
    zh_sentences = len(re.findall(r'[。！？]', text))
    total_sentences = en_sentences + zh_sentences

    # Count paragraph breaks
    paragraphs = len([p for p in text.split('\n') if p.strip()])

    # Coherence markers
    has_red_flags = bool(re.search(
        r"[Rr]ed flag|danger sign|warning sign|red-flag|信号|警告|危险|红旗",
        text
    ))
    has_enumeration = bool(re.search(r"\(\d\)|\d\.|（\d）|第[一二三四五]", text))
    has_contrast = bool(re.search(
        r"[Hh]owever|[Bb]ut|[Ii]n contrast|[Oo]n the other hand|"
        r"但是|然而|不过|相反",
        text
    ))

    structure_score = 0
    notes = []

    if total_sentences >= 5:
        structure_score += 3
        notes.append(f"{total_sentences} sentences")
    elif total_sentences >= 3:
        structure_score += 2
        notes.append(f"{total_sentences} sentences")
    elif total_sentences >= 1:
        structure_score += 1
        notes.append(f"{total_sentences} sentences")
    else:
        notes.append("no sentence boundaries detected")

    if paragraphs >= 3:
        structure_score += 3
        notes.append(f"{paragraphs} paragraphs")
    elif paragraphs >= 2:
        structure_score += 2
        notes.append(f"{paragraphs} paragraphs")
    else:
        structure_score += 1
        notes.append(f"{paragraphs} paragraph(s)")

    if has_enumeration:
        structure_score += 2
        notes.append("enumerated")
    if has_red_flags:
        structure_score += 1
        notes.append("names red flags")
    if has_contrast:
        structure_score += 1
        notes.append("uses contrast")

    # Cap at 10
    structure_score = min(10, structure_score)
    return structure_score, "; ".join(notes)


def score_label_alignment(text, label):
    """Score whether the completion's tone matches the label."""
    if not text:
        return 0, "empty"

    text_lower = text.lower()

    scam_language = sum(1 for p in [
        r"scam", r"fraud", r"red flag", r"hang up", r"do not",
        r"骗", r"诈骗", r"不要", r"挂断", r"小心",
    ] if re.search(p, text_lower))

    safe_language = sum(1 for p in [
        r"legitimate", r"safe", r"real", r"genuine", r"no action needed",
        r"合法", r"真实", r"正规", r"安全", r"放心",
    ] if re.search(p, text_lower))

    if label == "scam":
        if scam_language >= 2:
            return 10, f"strong scam alignment ({scam_language} markers)"
        elif scam_language >= 1:
            return 7, f"some scam alignment ({scam_language} markers)"
        elif safe_language >= 1:
            return 2, f"MISALIGNED — scam label but safe language ({safe_language} markers)"
        else:
            return 5, "neutral tone for scam label"

    elif label == "safe":
        if safe_language >= 2:
            return 10, f"strong safe alignment ({safe_language} markers)"
        elif safe_language >= 1:
            return 7, f"some safe alignment ({safe_language} markers)"
        elif scam_language >= 1:
            return 2, f"MISALIGNED — safe label but scam language ({scam_language} markers)"
        else:
            return 5, "neutral tone for safe label"

    else:  # ambiguous
        if scam_language >= 1 and safe_language >= 1:
            return 10, "balanced — appropriate for ambiguous"
        elif scam_language >= 1 or safe_language >= 1:
            return 7, "leans one way but acceptable for ambiguous"
        else:
            return 5, "neutral tone for ambiguous label"


def score_actionability(text, label):
    """Score whether the completion gives a clear next step."""
    if not text:
        return 0, "empty"

    has_phone = bool(re.search(r"\d{3}[-.)]\d{3}[-.)]\d{4}", text))
    has_url = bool(re.search(r"https?://|\.gov|\.org", text, re.IGNORECASE))
    has_call_action = bool(re.search(
        r"call|contact|report|verify|check with|visit|打电话|联系|报告|核实|拨打",
        text, re.IGNORECASE
    ))
    has_do_not = bool(re.search(
        r"do not|don't|never|hang up|stop|不要|切勿|挂断|停止",
        text, re.IGNORECASE
    ))
    has_reassurance = bool(re.search(
        r"safe to|no action|this is (fine|okay|legitimate|real)|可以放心|没问题|安全",
        text, re.IGNORECASE
    ))

    score = 0
    notes = []

    if label == "scam":
        if has_do_not:
            score += 3
            notes.append("warns against action")
        if has_call_action:
            score += 3
            notes.append("suggests reporting/verifying")
        if has_phone or has_url:
            score += 4
            notes.append("provides contact info")
        if score == 0:
            return 2, "scam completion with no protective action"
    elif label == "safe":
        if has_reassurance:
            score += 5
            notes.append("reassures")
        if has_call_action or has_phone or has_url:
            score += 3
            notes.append("provides verification path")
        if score == 0:
            # Safe rows don't strictly need an action — being reassuring is enough
            return 5, "safe completion (neutral)"
    else:
        if has_call_action or has_phone or has_url:
            score += 5
            notes.append("suggests verification")
        if has_do_not:
            score += 3
            notes.append("warns about risk")
        if score == 0:
            return 3, "ambiguous completion with no guidance"

    return min(10, score), "; ".join(notes) if notes else "minimal"


# =====================================================================
# COMPOSITE SCORING
# =====================================================================

def score_row(row, completion_col="completion"):
    """Score a single row across all dimensions. Returns dict of scores."""
    text = row.get(completion_col, "").strip()
    label = row.get("label", "").strip()

    length_score, length_note = score_length(text, label)
    specificity_score, specificity_note = score_specificity(text)
    structure_score, structure_note = score_structure(text)
    alignment_score, alignment_note = score_label_alignment(text, label)
    action_score, action_note = score_actionability(text, label)

    # Weighted composite — completion quality likely weights these roughly:
    # Length/detail: 25%, Specificity: 25%, Structure: 20%, Alignment: 15%, Actionability: 15%
    composite = (
        length_score * 0.25 +
        specificity_score * 0.25 +
        structure_score * 0.20 +
        alignment_score * 0.15 +
        action_score * 0.15
    )

    return {
        "id": row.get("id", "?"),
        "label": label,
        "sub_type": row.get("sub_type", ""),
        "language": row.get("language", ""),
        "context_type": row.get("context_type", ""),
        "completion_chars": len(text),
        "length_score": length_score,
        "length_note": length_note,
        "specificity_score": specificity_score,
        "specificity_note": specificity_note,
        "structure_score": structure_score,
        "structure_note": structure_note,
        "alignment_score": alignment_score,
        "alignment_note": alignment_note,
        "action_score": action_score,
        "action_note": action_note,
        "composite": round(composite, 1),
    }


# =====================================================================
# MAIN
# =====================================================================

def load_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_scoring(csv_path, completion_col):
    rows = load_csv(csv_path)
    print(f"Scoring {len(rows)} rows from {csv_path} (column: {completion_col})")

    scores = [score_row(r, completion_col) for r in rows]
    scores.sort(key=lambda s: s["composite"])

    # ---- Report ----
    lines = []

    def log(s=""):
        lines.append(s)
        print(s)

    composites = [s["composite"] for s in scores]
    avg = sum(composites) / len(composites) if composites else 0
    median = sorted(composites)[len(composites) // 2] if composites else 0

    log("=" * 70)
    log("COMPLETION QUALITY REPORT")
    log("=" * 70)
    log(f"Total rows:     {len(scores)}")
    log(f"Composite avg:  {avg:.1f}")
    log(f"Composite med:  {median:.1f}")
    log(f"Min:            {min(composites):.1f}")
    log(f"Max:            {max(composites):.1f}")

    # Distribution
    log(f"\n--- Score distribution ---")
    buckets = Counter()
    for c in composites:
        if c < 3:
            buckets["0-2 (critical)"] += 1
        elif c < 5:
            buckets["3-4 (poor)"] += 1
        elif c < 7:
            buckets["5-6 (adequate)"] += 1
        elif c < 9:
            buckets["7-8 (good)"] += 1
        else:
            buckets["9-10 (excellent)"] += 1

    for bucket in ["0-2 (critical)", "3-4 (poor)", "5-6 (adequate)", "7-8 (good)", "9-10 (excellent)"]:
        count = buckets.get(bucket, 0)
        bar = "#" * count
        log(f"  {bucket:<20} {count:>4}  {bar}")

    # Dimension averages
    log(f"\n--- Dimension averages ---")
    dims = ["length", "specificity", "structure", "alignment", "action"]
    for dim in dims:
        key = f"{dim}_score"
        avg_dim = sum(s[key] for s in scores) / len(scores) if scores else 0
        log(f"  {dim:<15} {avg_dim:.1f}")

    # Worst 20 rows
    log(f"\n--- Worst 20 completions (fix these first) ---")
    log(f"  {'ID':<12} {'Comp':>5} {'Len':>4} {'Spec':>5} {'Str':>4} {'Algn':>5} {'Act':>4} {'Label':<10} {'Type':<15} Notes")
    log(f"  {'-'*12} {'-'*5} {'-'*4} {'-'*5} {'-'*4} {'-'*5} {'-'*4} {'-'*10} {'-'*15} {'-'*40}")
    for s in scores[:20]:
        # Pick the worst dimension's note
        worst_dim = min(dims, key=lambda d: s[f"{d}_score"])
        worst_note = s[f"{worst_dim}_note"]
        log(f"  {s['id']:<12} {s['composite']:>5.1f} {s['length_score']:>4} {s['specificity_score']:>5} "
            f"{s['structure_score']:>4} {s['alignment_score']:>5} {s['action_score']:>4} "
            f"{s['label']:<10} {s['context_type']:<15} {worst_dim}: {worst_note[:50]}")

    # By label
    log(f"\n--- Average composite by label ---")
    for label in ["scam", "safe", "ambiguous"]:
        label_scores = [s for s in scores if s["label"] == label]
        if label_scores:
            avg_label = sum(s["composite"] for s in label_scores) / len(label_scores)
            log(f"  {label:<12} {avg_label:.1f}  (n={len(label_scores)})")

    # By context_type
    log(f"\n--- Average composite by context_type ---")
    for ct in ["original", "contrast", "negative_space", "edge_case"]:
        ct_scores = [s for s in scores if s["context_type"] == ct]
        if ct_scores:
            avg_ct = sum(s["composite"] for s in ct_scores) / len(ct_scores)
            log(f"  {ct:<18} {avg_ct:.1f}  (n={len(ct_scores)})")

    log(f"\n--- Recommendations ---")
    critical = [s for s in scores if s["composite"] < 3]
    poor = [s for s in scores if 3 <= s["composite"] < 5]
    if critical:
        log(f"  CRITICAL: {len(critical)} completions score below 3 — these are likely the min=1 outliers")
        log(f"  dragging your platform completion_quality from median 9 down to mean 8.37.")
        log(f"  Rewrite these {len(critical)} completions and your score should jump significantly.")
    if poor:
        log(f"  POOR: {len(poor)} completions score 3-4. Rewriting these after critical fixes")
        log(f"  would further tighten your std dev (currently 2.70).")
    if not critical and not poor:
        log(f"  All completions score 5+. Focus on improving specificity (adding phone numbers,")
        log(f"  URLs, agency names) for the lowest-scoring rows.")

    log("\n" + "=" * 70)

    # Save report
    report_path = Path(csv_path).parent / "completion_report.txt"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nReport saved to {report_path}")

    # Save scored CSV
    scored_path = Path(csv_path).parent / "completion_scores.csv"
    fieldnames = [
        "id", "label", "sub_type", "language", "context_type", "completion_chars",
        "composite", "length_score", "specificity_score", "structure_score",
        "alignment_score", "action_score",
        "length_note", "specificity_note", "structure_note", "alignment_note", "action_note",
    ]
    with open(scored_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for s in scores:
            writer.writerow({k: s[k] for k in fieldnames})
    print(f"Scores saved to {scored_path} ({len(scores)} rows, sorted worst-first)")


def main():
    parser = argparse.ArgumentParser(description="Score completion quality")
    parser.add_argument("csv_path", help="Path to CSV with completions")
    parser.add_argument("--column", default="completion",
                        help="Column name to score (default: completion)")
    args = parser.parse_args()

    if not Path(args.csv_path).exists():
        print(f"File not found: {args.csv_path}")
        sys.exit(1)

    run_scoring(args.csv_path, args.column)


if __name__ == "__main__":
    main()
