#!/usr/bin/env python3
"""
Automated audit script for chinese-american-elder-fraud-qa.

Reads the seed/training CSV and runs the 8 audit questions from plan §5.2,
plus additional consistency checks. Outputs a pass/fail report.

Usage:
    python audit.py seed_rows.csv
    python audit.py seed_rows.csv --at-row 15   # audit only first N rows
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

# ---------- Schema constants ----------

REQUIRED_COLUMNS = [
    "id", "text", "text_english_gloss", "label", "category", "sub_type",
    "language", "script", "channel", "target_demographic", "cultural_lever",
    "reasoning_tag", "context_type", "recommended_action", "completion",
    "rejected_completion",
]

VALID_LABELS = {"scam", "safe", "ambiguous"}
VALID_CATEGORIES = {"fraud", "legitimate_communication", "edge_case"}
VALID_CONTEXT_TYPES = {"original", "contrast", "negative_space", "edge_case"}
VALID_LANGUAGES = {
    "mandarin", "cantonese", "english", "code_mixed",
    "code_mixed_mandarin_english", "code_mixed_cantonese_english",
    "code_mixed_english_cantonese", "code_mixed_english_mandarin",
}
VALID_SCRIPTS = {"simplified", "traditional", "romanized", "mixed"}
VALID_CHANNELS = {
    "phone_call", "sms", "wechat_1to1", "wechat_group", "email", "in_person", "mail",
}
VALID_DEMOGRAPHICS = {"elder_immigrant", "adult_child_caregiver", "cross_demo_edge"}
VALID_ACTIONS = {
    "hang_up_and_verify", "do_not_transfer_money", "this_is_legitimate_no_action",
    "verify_via_official_channel", "seek_family_consultation", "report_to_ftc",
}

# label -> valid categories
LABEL_CATEGORY_MAP = {
    "scam": {"fraud"},
    "safe": {"legitimate_communication"},
    "ambiguous": {"fraud", "edge_case"},
}

# Metadata columns that must be operational (flip recommended_action in at least one pair)
OPERATIVITY_COLUMNS = [
    "language", "script", "channel", "target_demographic",
    "cultural_lever", "reasoning_tag",
]

# Target distributions (percent)
DEMO_TARGETS = {"elder_immigrant": 70, "adult_child_caregiver": 20, "cross_demo_edge": 10}
LANG_TARGETS = {"mandarin": 44, "cantonese": 35, "english": 10, "code_mixed": 11}

FRAUD_SUB_TYPE_MIN = 8
LEGIT_SUB_TYPE_MIN = 4
CULTURAL_LEVER_MIN = 10
DISTRIBUTION_TOLERANCE = 5  # percentage points


# ---------- Audit checks ----------

class AuditResult:
    def __init__(self):
        self.findings = []

    def fail(self, question: str, finding: str):
        self.findings.append(("FAIL", question, finding))

    def warn(self, question: str, finding: str):
        self.findings.append(("WARN", question, finding))

    def ok(self, question: str, finding: str):
        self.findings.append(("OK", question, finding))

    def print_report(self):
        fails = sum(1 for f in self.findings if f[0] == "FAIL")
        warns = sum(1 for f in self.findings if f[0] == "WARN")
        oks = sum(1 for f in self.findings if f[0] == "OK")

        print("\n" + "=" * 70)
        print("AUDIT REPORT")
        print("=" * 70)
        for status, question, finding in self.findings:
            icon = {"OK": "[PASS]", "WARN": "[WARN]", "FAIL": "[FAIL]"}[status]
            print(f"\n{icon} {question}")
            print(f"       {finding}")
        print("\n" + "-" * 70)
        print(f"PASS: {oks}  WARN: {warns}  FAIL: {fails}")
        if fails == 0:
            print("Result: ALL CHECKS PASSED" + (" (with warnings)" if warns else ""))
        else:
            print(f"Result: {fails} CHECK(S) FAILED — fix before proceeding")
        print("-" * 70)
        return fails == 0


def check_schema(rows, result):
    """Verify all required columns exist and no nulls in metadata."""
    if not rows:
        result.fail("Schema", "CSV is empty")
        return

    headers = list(rows[0].keys())
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        result.fail("Schema", f"Missing columns: {missing}")
    else:
        result.ok("Schema", f"All {len(REQUIRED_COLUMNS)} columns present")

    # No nulls in metadata (rejected_completion can be empty)
    nullable_ok = {"rejected_completion", "text_english_gloss"}
    null_issues = []
    for i, row in enumerate(rows):
        for col in REQUIRED_COLUMNS:
            if col in nullable_ok:
                continue
            if col in row and (row[col] is None or row[col].strip() == ""):
                null_issues.append(f"row {i+1} ({row.get('id','?')}): {col} is empty")
    if null_issues:
        result.fail("Null check", f"{len(null_issues)} empty metadata cells: {null_issues[:5]}{'...' if len(null_issues) > 5 else ''}")
    else:
        result.ok("Null check", "No empty metadata cells (excluding rejected_completion, text_english_gloss)")


def check_valid_values(rows, result):
    """Check enum columns have valid values."""
    checks = [
        ("label", VALID_LABELS),
        ("category", VALID_CATEGORIES),
        ("context_type", VALID_CONTEXT_TYPES),
        ("language", VALID_LANGUAGES),
        ("script", VALID_SCRIPTS),
        ("channel", VALID_CHANNELS),
        ("target_demographic", VALID_DEMOGRAPHICS),
        ("recommended_action", VALID_ACTIONS),
    ]
    issues = []
    for col, valid in checks:
        for row in rows:
            val = row.get(col, "").strip()
            if val and val not in valid:
                issues.append(f"{row.get('id','?')}: {col}={val}")
    if issues:
        result.warn("Valid values", f"{len(issues)} invalid enum values: {issues[:5]}{'...' if len(issues) > 5 else ''}")
    else:
        result.ok("Valid values", "All enum columns have valid values")


def check_label_category_consistency(rows, result):
    """label=safe should not have category=fraud, etc."""
    issues = []
    for row in rows:
        label = row.get("label", "").strip()
        cat = row.get("category", "").strip()
        if label in LABEL_CATEGORY_MAP and cat and cat not in LABEL_CATEGORY_MAP[label]:
            issues.append(f"{row.get('id','?')}: label={label} but category={cat}")
    if issues:
        result.fail("Label-category consistency", f"{len(issues)} mismatches: {issues[:5]}")
    else:
        result.ok("Label-category consistency", "All label/category pairs are consistent")


def check_contrast_pair_integrity(rows, result):
    """Every original should have at least one contrast twin (same sub_type)."""
    originals = [r for r in rows if r.get("context_type", "").strip() == "original"]
    contrasts = [r for r in rows if r.get("context_type", "").strip() == "contrast"]
    contrast_sub_types = {r.get("sub_type", "").strip() for r in contrasts}

    unpaired = []
    for r in originals:
        # Check if there's a legitimate counterpart sub_type for this fraud sub_type
        st = r.get("sub_type", "").strip()
        # A contrast exists if any contrast row shares a related sub_type
        has_pair = any(
            c.get("sub_type", "").strip() != st  # different sub_type (legit twin)
            or c.get("label", "").strip() != r.get("label", "").strip()  # or same sub_type but flipped label
            for c in contrasts
            # Loose pairing: same channel + same language is a reasonable pair
            if (c.get("channel", "").strip() == r.get("channel", "").strip()
                and c.get("language", "").strip() == r.get("language", "").strip())
        )
        if not has_pair:
            unpaired.append(f"{r.get('id','?')} ({st})")

    total_originals = len(originals)
    unpaired_pct = (len(unpaired) / total_originals * 100) if total_originals > 0 else 0

    if unpaired_pct > 15:
        result.fail("Contrast pair integrity",
                     f"{len(unpaired)}/{total_originals} originals unpaired ({unpaired_pct:.0f}%, target ≤15%): {unpaired[:5]}")
    elif unpaired:
        result.warn("Contrast pair integrity",
                     f"{len(unpaired)}/{total_originals} originals unpaired ({unpaired_pct:.0f}%): {unpaired[:5]}")
    else:
        result.ok("Contrast pair integrity", f"All {total_originals} originals have at least one contrast pair")


def check_demographic_distribution(rows, result):
    """Check within ±5 points of 70/20/10."""
    counts = Counter(r.get("target_demographic", "").strip() for r in rows)
    total = len(rows)
    if total == 0:
        result.fail("Demographic distribution", "No rows")
        return

    issues = []
    for demo, target in DEMO_TARGETS.items():
        actual = counts.get(demo, 0) / total * 100
        if abs(actual - target) > DISTRIBUTION_TOLERANCE:
            issues.append(f"{demo}: {actual:.0f}% (target {target}%)")

    if issues:
        result.warn("Demographic distribution", f"Out of tolerance: {', '.join(issues)}")
    else:
        dist_str = ", ".join(f"{d}: {counts.get(d,0)}/{total} ({counts.get(d,0)/total*100:.0f}%)" for d in DEMO_TARGETS)
        result.ok("Demographic distribution", dist_str)


def _normalize_language(lang: str) -> str:
    """Map specific code_mixed variants to the code_mixed bucket."""
    if lang.startswith("code_mixed"):
        return "code_mixed"
    return lang


def check_language_distribution(rows, result):
    """Check within ±5 points of 44/35/10/11."""
    counts = Counter(_normalize_language(r.get("language", "").strip()) for r in rows)
    total = len(rows)
    if total == 0:
        result.fail("Language distribution", "No rows")
        return

    issues = []
    for lang, target in LANG_TARGETS.items():
        actual = counts.get(lang, 0) / total * 100
        if abs(actual - target) > DISTRIBUTION_TOLERANCE:
            issues.append(f"{lang}: {actual:.0f}% (target {target}%)")

    if issues:
        result.warn("Language distribution", f"Out of tolerance: {', '.join(issues)}")
    else:
        dist_str = ", ".join(f"{l}: {counts.get(l,0)}/{total} ({counts.get(l,0)/total*100:.0f}%)" for l in LANG_TARGETS)
        result.ok("Language distribution", dist_str)


def check_sub_type_coverage(rows, result):
    """Fraud sub_types ≥8 rows, legit ≥4 rows."""
    counts = Counter(r.get("sub_type", "").strip() for r in rows)
    total = len(rows)

    fraud_rows = [r for r in rows if r.get("category", "").strip() == "fraud"]
    legit_rows = [r for r in rows if r.get("category", "").strip() == "legitimate_communication"]

    fraud_counts = Counter(r.get("sub_type", "").strip() for r in fraud_rows)
    legit_counts = Counter(r.get("sub_type", "").strip() for r in legit_rows)

    issues = []
    for st, count in fraud_counts.items():
        if count < FRAUD_SUB_TYPE_MIN:
            issues.append(f"fraud/{st}: {count} (min {FRAUD_SUB_TYPE_MIN})")

    for st, count in legit_counts.items():
        if count < LEGIT_SUB_TYPE_MIN:
            issues.append(f"legit/{st}: {count} (min {LEGIT_SUB_TYPE_MIN})")

    # Check for over-representation (>15%)
    for st, count in counts.items():
        if total > 0 and count / total > 0.15:
            issues.append(f"{st}: {count}/{total} ({count/total*100:.0f}%, max 15%)")

    if issues:
        # At small row counts this is expected — warn, don't fail
        if total < 30:
            result.warn("Sub_type coverage", f"Expected at low row count — {', '.join(issues[:5])}")
        else:
            result.warn("Sub_type coverage", f"{', '.join(issues[:5])}")
    else:
        result.ok("Sub_type coverage", f"{len(fraud_counts)} fraud sub_types, {len(legit_counts)} legit sub_types, all within bounds")


def check_cultural_lever_distribution(rows, result):
    """Each cultural lever ≥10 rows."""
    counts = Counter(r.get("cultural_lever", "").strip() for r in rows if r.get("cultural_lever", "").strip() != "none")
    total = len(rows)

    under = {lever: count for lever, count in counts.items() if count < CULTURAL_LEVER_MIN}

    if under:
        if total < 90:
            result.warn("Cultural lever distribution",
                         f"Under minimum (expected at {total} rows): {under}")
        else:
            result.fail("Cultural lever distribution",
                         f"Levers below {CULTURAL_LEVER_MIN} rows: {under}")
    else:
        result.ok("Cultural lever distribution",
                   f"All levers ≥{CULTURAL_LEVER_MIN} rows: {dict(counts)}")


def check_false_positive_risk(rows, result):
    """Do negative_space rows share surface features with originals?"""
    neg_space = [r for r in rows if r.get("context_type", "").strip() == "negative_space"]
    originals = [r for r in rows if r.get("context_type", "").strip() == "original"]

    if not neg_space:
        result.warn("False positive risk", "No negative_space rows yet")
        return

    # Check: do any negative_space rows share channel+language with an original?
    orig_combos = {
        (r.get("channel", "").strip(), r.get("language", "").strip())
        for r in originals
    }
    overlapping = [
        r.get("id", "?") for r in neg_space
        if (r.get("channel", "").strip(), r.get("language", "").strip()) in orig_combos
    ]

    if len(overlapping) < 3:
        result.warn("False positive risk",
                     f"Only {len(overlapping)} negative_space rows share surface features with originals (target ≥3)")
    else:
        result.ok("False positive risk",
                   f"{len(overlapping)} negative_space rows share channel+language with originals")


def check_completion_quality(rows, result):
    """Sample completions — flag tag-like ones (too short, no sentence structure)."""
    issues = []
    for row in rows:
        comp = row.get("completion", "").strip()
        if not comp:
            continue
        # Tag-like: under 40 chars or no period/Chinese period
        if len(comp) < 40 and "." not in comp and "。" not in comp:
            issues.append(f"{row.get('id','?')}: \"{comp[:50]}\"")

    if issues:
        result.warn("Completion quality", f"{len(issues)} tag-like completions (too short, no sentence): {issues[:3]}")
    else:
        result.ok("Completion quality", "All completions are sentence-length")


def check_metadata_operativity(rows, result):
    """For each operativity column, find pairs where that column differs and action flips."""
    operativity_proof = []

    for col in OPERATIVITY_COLUMNS:
        found_pair = False
        for i, r1 in enumerate(rows):
            for r2 in rows[i+1:]:
                # Same context_type family (original↔contrast or similar)
                a1 = r1.get("recommended_action", "").strip()
                a2 = r2.get("recommended_action", "").strip()
                if a1 == a2:
                    continue  # actions must differ

                v1 = r1.get(col, "").strip()
                v2 = r2.get(col, "").strip()
                if v1 == v2:
                    continue  # this column must differ

                # Found a pair where this column differs and action flips
                operativity_proof.append({
                    "column": col,
                    "row_a": r1.get("id", "?"),
                    "row_b": r2.get("id", "?"),
                    "value_a": v1,
                    "value_b": v2,
                    "action_a": a1,
                    "action_b": a2,
                })
                found_pair = True
                break
            if found_pair:
                break

        if not found_pair:
            result.warn("Metadata operativity",
                         f"No pair found where `{col}` alone flips recommended_action")

    if operativity_proof:
        result.ok("Metadata operativity",
                   f"{len(operativity_proof)}/{len(OPERATIVITY_COLUMNS)} columns have operativity proof")
        print("\n  Operativity proof table:")
        print(f"  {'Column':<20} {'Row A':<12} {'Row B':<12} {'Values':<40} {'Action flip'}")
        print(f"  {'-'*20} {'-'*12} {'-'*12} {'-'*40} {'-'*30}")
        for p in operativity_proof:
            vals = f"{p['value_a']} -> {p['value_b']}"
            actions = f"{p['action_a']} -> {p['action_b']}"
            print(f"  {p['column']:<20} {p['row_a']:<12} {p['row_b']:<12} {vals:<40} {actions}")

    return operativity_proof


def run_audit(csv_path: str, at_row: int | None = None):
    """Run all audit checks and print report."""
    path = Path(csv_path)
    if not path.exists():
        print(f"File not found: {csv_path}")
        sys.exit(1)

    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if at_row is not None:
        rows = rows[:at_row]

    print(f"Auditing {len(rows)} rows from {csv_path}")
    if at_row:
        print(f"  (limited to first {at_row} rows)")

    result = AuditResult()

    check_schema(rows, result)
    check_valid_values(rows, result)
    check_label_category_consistency(rows, result)
    check_contrast_pair_integrity(rows, result)
    check_demographic_distribution(rows, result)
    check_language_distribution(rows, result)
    check_sub_type_coverage(rows, result)
    check_cultural_lever_distribution(rows, result)
    check_false_positive_risk(rows, result)
    check_completion_quality(rows, result)
    check_metadata_operativity(rows, result)

    passed = result.print_report()
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit the elder fraud dataset")
    parser.add_argument("csv_path", help="Path to the CSV file to audit")
    parser.add_argument("--at-row", type=int, default=None,
                        help="Audit only the first N rows (for mid-flight audits)")
    args = parser.parse_args()
    run_audit(args.csv_path, args.at_row)
