#!/usr/bin/env python3
"""
Post-run inspection script for chinese-american-elder-fraud-qa.

Compares the adapted output (with enhanced_completion, reasoning_trace)
against the original seed data to flag disagreements, misclassifications,
and quality issues.

Outputs:
  - inspection_report.txt   (human-readable triage report)
  - flagged_rows.csv        (rows needing review, sorted by severity)

Usage:
    python inspect_adapted.py day6_artifacts/06_adapted_output.csv seed_rows.csv
    python inspect_adapted.py day6_artifacts/06_adapted_output.csv training_rows.csv
"""

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path


# =====================================================================
# CLASSIFICATION DETECTION
# =====================================================================

# Keywords that indicate the enhanced_completion classified something as a scam
SCAM_SIGNALS = [
    r"\bscam\b", r"\bfraud\b", r"\bfraudulent\b", r"\bdeceptive\b",
    r"\bsuspicious\b", r"\bdo not (send|wire|transfer|pay)\b",
    r"\bhang up\b", r"\bphishing\b", r"\bimpersonat",
    # Chinese
    r"骗", r"诈骗", r"欺诈", r"不要(汇|转|打)款", r"挂断",
]

# Keywords that indicate the enhanced_completion classified something as legitimate
SAFE_SIGNALS = [
    r"\blegitimate\b", r"\bauthentic\b", r"\bgenuine\b", r"\breal\b",
    r"\bno.{0,10}scam\b", r"\bthis is (a )?legitimate\b",
    r"\bsafe to proceed\b", r"\bno action needed\b",
    r"\bverified\b", r"\bnot.{0,15}fraud",
    # Chinese
    r"合法", r"正规", r"真实", r"可信",
]

SCAM_PATTERNS = [re.compile(p, re.IGNORECASE) for p in SCAM_SIGNALS]
SAFE_PATTERNS = [re.compile(p, re.IGNORECASE) for p in SAFE_SIGNALS]


def detect_classification(text):
    """Infer whether the enhanced_completion says scam, safe, or unclear."""
    if not text:
        return "empty"
    scam_hits = sum(1 for p in SCAM_PATTERNS if p.search(text))
    safe_hits = sum(1 for p in SAFE_PATTERNS if p.search(text))

    if scam_hits > 0 and safe_hits == 0:
        return "scam"
    if safe_hits > 0 and scam_hits == 0:
        return "safe"
    if scam_hits > 0 and safe_hits > 0:
        return "mixed"
    return "unclear"


# =====================================================================
# CULTURAL LEVER EXTRACTION
# =====================================================================

LEVER_NAMES = [
    "filial piety", "authority deference", "face-saving", "face saving",
    "fear of home-country authorities", "fear of home country authorities",
    "health anxiety", "fortune", "superstition", "collectivist pressure",
    # Chinese equivalents
    "孝道", "孝顺", "面子", "权威",
]


def extract_levers(text):
    """Find cultural lever names mentioned in the enhanced_completion."""
    if not text:
        return []
    found = []
    text_lower = text.lower()
    for lever in LEVER_NAMES:
        if lever.lower() in text_lower:
            found.append(lever)
    return found


# =====================================================================
# CHECKS
# =====================================================================

class Flag:
    """A single flagged issue on a row."""
    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    INFO = "INFO"

    def __init__(self, row_id, severity, check_name, message, details=""):
        self.row_id = row_id
        self.severity = severity
        self.check = check_name
        self.message = message
        self.details = details

    def __repr__(self):
        return f"[{self.severity}] {self.row_id} — {self.check}: {self.message}"


def check_label_agreement(row, enhanced_text):
    """Does the enhanced_completion agree with the hand-authored label?"""
    flags = []
    label = row.get("label", "").strip()
    detected = detect_classification(enhanced_text)

    if label == "scam" and detected == "safe":
        flags.append(Flag(
            row["id"], Flag.CRITICAL, "label_disagreement",
            f"Label is 'scam' but enhanced_completion reads as SAFE",
            f"detected={detected}"
        ))
    elif label == "safe" and detected == "scam":
        flags.append(Flag(
            row["id"], Flag.CRITICAL, "label_disagreement",
            f"Label is 'safe' but enhanced_completion reads as SCAM (run_001 bug pattern!)",
            f"detected={detected}"
        ))
    elif label == "ambiguous" and detected in ("scam", "safe"):
        flags.append(Flag(
            row["id"], Flag.WARNING, "label_disagreement",
            f"Label is 'ambiguous' but enhanced_completion is confident: {detected}",
            f"detected={detected}"
        ))
    elif detected == "mixed":
        flags.append(Flag(
            row["id"], Flag.WARNING, "mixed_signals",
            f"Enhanced_completion contains both scam and safe language",
            f"label={label}"
        ))
    elif detected == "unclear":
        flags.append(Flag(
            row["id"], Flag.INFO, "unclear_classification",
            f"Could not detect a clear classification in enhanced_completion",
            f"label={label}"
        ))

    return flags


def check_lever_agreement(row, enhanced_text):
    """Does the enhanced_completion name the correct cultural lever?"""
    flags = []
    label = row.get("label", "").strip()
    authored_lever = row.get("cultural_lever", "").strip()

    # Only check for fraud/ambiguous rows — safe rows shouldn't name a lever
    if label == "safe":
        mentioned = extract_levers(enhanced_text)
        if mentioned:
            flags.append(Flag(
                row["id"], Flag.WARNING, "lever_on_safe_row",
                f"Safe row but enhanced_completion names cultural lever(s): {mentioned}",
                f"This may indicate the model is over-analyzing a legitimate message"
            ))
        return flags

    if not authored_lever or authored_lever == "none":
        return flags

    mentioned = extract_levers(enhanced_text)
    if not mentioned:
        flags.append(Flag(
            row["id"], Flag.WARNING, "lever_missing",
            f"Expected lever '{authored_lever}' but enhanced_completion names none",
        ))
    else:
        # Normalize for comparison
        authored_normalized = authored_lever.lower().replace("_", " ")
        mentioned_normalized = [m.lower() for m in mentioned]
        if not any(authored_normalized in m or m in authored_normalized for m in mentioned_normalized):
            flags.append(Flag(
                row["id"], Flag.INFO, "lever_mismatch",
                f"Authored lever='{authored_lever}', model mentioned={mentioned}",
            ))

    return flags


def check_next_step(row, enhanced_text):
    """Does the enhanced_completion include a concrete next step?"""
    flags = []
    if not enhanced_text:
        return flags

    # Look for phone numbers, URLs, agency names
    has_phone = bool(re.search(r"\d{3}[-.)]\d{3}[-.)]\d{4}", enhanced_text))
    has_url = bool(re.search(r"https?://|\.gov|\.org|\.com", enhanced_text, re.IGNORECASE))
    has_agency = bool(re.search(
        r"FTC|FBI|IC3|USCIS|APS|adult protective|police|local police|"
        r"Social Security|Medicare|IRS|county|district attorney",
        enhanced_text, re.IGNORECASE
    ))
    has_action_verb = bool(re.search(
        r"\b(call|contact|report|verify|visit|check with|hang up|do not)\b",
        enhanced_text, re.IGNORECASE
    ))

    if not (has_phone or has_url or has_agency) and not has_action_verb:
        flags.append(Flag(
            row["id"], Flag.WARNING, "no_next_step",
            "Enhanced_completion lacks a concrete next step (no phone, URL, agency, or action verb)",
        ))

    return flags


def check_completion_length(row, enhanced_text):
    """Flag if enhanced_completion is suspiciously short or long."""
    flags = []
    if not enhanced_text:
        flags.append(Flag(
            row["id"], Flag.CRITICAL, "empty_enhanced",
            "Enhanced_completion is empty",
        ))
        return flags

    word_count = len(enhanced_text.split())
    if word_count < 30:
        flags.append(Flag(
            row["id"], Flag.WARNING, "short_enhanced",
            f"Enhanced_completion is only {word_count} words (expected detailed coaching)",
        ))
    elif word_count > 800:
        flags.append(Flag(
            row["id"], Flag.INFO, "long_enhanced",
            f"Enhanced_completion is {word_count} words (may be padded)",
        ))

    return flags


def check_safe_row_framing(row, enhanced_text):
    """For safe rows: does the enhanced_completion open with a clear 'legitimate' verdict?"""
    flags = []
    label = row.get("label", "").strip()
    if label != "safe" or not enhanced_text:
        return flags

    # Check first 200 chars for a clear legitimacy statement
    opening = enhanced_text[:200].lower()
    legitimacy_openers = [
        "legitimate", "authentic", "genuine", "this is a real",
        "this message is legitimate", "not a scam", "safe",
        "合法", "正规", "真实",
    ]
    has_clear_opener = any(word in opening for word in legitimacy_openers)
    if not has_clear_opener:
        flags.append(Flag(
            row["id"], Flag.WARNING, "safe_row_unclear_opener",
            "Safe row but enhanced_completion doesn't open with a clear legitimacy verdict",
            f"Opening: {enhanced_text[:150]}..."
        ))

    return flags


# =====================================================================
# MAIN
# =====================================================================

def load_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_lookup(rows, key="id"):
    return {r[key].strip(): r for r in rows if r.get(key)}


def run_inspection(adapted_path, original_path):
    adapted_rows = load_csv(adapted_path)
    original_rows = load_csv(original_path)
    original_lookup = build_lookup(original_rows)

    print(f"Adapted rows:  {len(adapted_rows)}")
    print(f"Original rows: {len(original_rows)}")

    # Match adapted rows to originals by id
    all_flags = []
    matched = 0
    unmatched = []

    for arow in adapted_rows:
        row_id = arow.get("id", "").strip()
        original = original_lookup.get(row_id)
        if not original:
            unmatched.append(row_id)
            continue
        matched += 1

        enhanced = arow.get("enhanced_completion", "").strip()

        # Run all checks
        all_flags.extend(check_label_agreement(original, enhanced))
        all_flags.extend(check_lever_agreement(original, enhanced))
        all_flags.extend(check_next_step(original, enhanced))
        all_flags.extend(check_completion_length(original, enhanced))
        all_flags.extend(check_safe_row_framing(original, enhanced))

    print(f"Matched:       {matched}")
    if unmatched:
        print(f"Unmatched IDs: {unmatched[:5]}{'...' if len(unmatched) > 5 else ''}")

    # Tally
    critical = [f for f in all_flags if f.severity == Flag.CRITICAL]
    warnings = [f for f in all_flags if f.severity == Flag.WARNING]
    infos = [f for f in all_flags if f.severity == Flag.INFO]

    # ---- Summary stats ----
    # Classification agreement rate
    agree = 0
    disagree = 0
    for arow in adapted_rows:
        row_id = arow.get("id", "").strip()
        original = original_lookup.get(row_id)
        if not original:
            continue
        label = original.get("label", "").strip()
        detected = detect_classification(arow.get("enhanced_completion", ""))
        if (label == "scam" and detected == "scam") or (label == "safe" and detected == "safe"):
            agree += 1
        elif (label == "scam" and detected == "safe") or (label == "safe" and detected == "scam"):
            disagree += 1

    # Safe row accuracy
    safe_rows = [r for r in adapted_rows if original_lookup.get(r.get("id", "").strip(), {}).get("label", "") == "safe"]
    safe_correct = sum(
        1 for r in safe_rows
        if detect_classification(r.get("enhanced_completion", "")) in ("safe", "unclear")
    )
    safe_misclassified = sum(
        1 for r in safe_rows
        if detect_classification(r.get("enhanced_completion", "")) == "scam"
    )

    # ---- Report ----
    lines = []

    def log(s=""):
        lines.append(s)
        print(s)

    log("\n" + "=" * 70)
    log("INSPECTION REPORT")
    log("=" * 70)

    log(f"\n--- Summary ---")
    log(f"Total adapted rows:      {len(adapted_rows)}")
    log(f"Matched to originals:    {matched}")
    log(f"Classification agree:    {agree}")
    log(f"Classification disagree: {disagree}")
    log(f"Safe rows total:         {len(safe_rows)}")
    log(f"Safe rows correct:       {safe_correct}")
    log(f"Safe rows misclassified: {safe_misclassified}  {'<-- DAY 1 BUG PATTERN' if safe_misclassified > 0 else '(clean!)'}")
    if len(safe_rows) > 0:
        log(f"Safe row accuracy:       {safe_correct / len(safe_rows) * 100:.0f}%")

    log(f"\n--- Flag counts ---")
    log(f"CRITICAL: {len(critical)}")
    log(f"WARNING:  {len(warnings)}")
    log(f"INFO:     {len(infos)}")

    # Group by check name
    log(f"\n--- By check ---")
    check_counts = Counter(f.check for f in all_flags)
    for check, count in check_counts.most_common():
        log(f"  {check:<30} {count}")

    # Print all critical flags
    if critical:
        log(f"\n--- CRITICAL flags (fix these first) ---")
        for f in critical:
            log(f"  {f.row_id:<12} {f.check}: {f.message}")
            if f.details:
                log(f"               {f.details}")

    # Print all warnings
    if warnings:
        log(f"\n--- WARNING flags ---")
        for f in warnings:
            log(f"  {f.row_id:<12} {f.check}: {f.message}")
            if f.details:
                log(f"               {f.details}")

    # Print infos (truncated)
    if infos:
        log(f"\n--- INFO flags (first 20) ---")
        for f in infos[:20]:
            log(f"  {f.row_id:<12} {f.check}: {f.message}")
        if len(infos) > 20:
            log(f"  ... and {len(infos) - 20} more")

    # Recommendations
    log(f"\n--- Recommendations ---")
    if safe_misclassified > 0:
        log(f"  1. BLUEPRINT FIX: {safe_misclassified} safe rows misclassified as scam.")
        log(f"     The run_001 pattern is recurring. Strengthen the anti-bias guard on safe rows")
        log(f"     or add explicit examples to the blueprint.")
    if check_counts.get("no_next_step", 0) > 5:
        log(f"  2. BLUEPRINT FIX: {check_counts['no_next_step']} rows lack concrete next steps.")
        log(f"     Strengthen the 'end with a concrete next step' instruction.")
    if check_counts.get("lever_missing", 0) > 5:
        log(f"  3. BLUEPRINT FIX: {check_counts['lever_missing']} rows don't name cultural levers.")
        log(f"     The model may be ignoring the lever instruction. Consider inlining lever")
        log(f"     names into the text column as a fallback.")
    if check_counts.get("short_enhanced", 0) > 5:
        log(f"  4. LENGTH FIX: {check_counts['short_enhanced']} enhanced_completions are too short.")
        log(f"     Try length='extensive' or strengthen the blueprint detail instructions.")
    if len(critical) == 0 and len(warnings) < 5:
        log(f"  Dataset looks clean. Proceed to dataset card and submission.")

    log(f"\n" + "=" * 70)

    # Save report
    report_path = Path(adapted_path).parent / "inspection_report.txt"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nReport saved to {report_path}")

    # Save flagged rows CSV
    if all_flags:
        flagged_path = Path(adapted_path).parent / "flagged_rows.csv"
        with open(flagged_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["row_id", "severity", "check", "message", "details"])
            writer.writeheader()
            # Sort: critical first, then warning, then info
            severity_order = {Flag.CRITICAL: 0, Flag.WARNING: 1, Flag.INFO: 2}
            sorted_flags = sorted(all_flags, key=lambda f: (severity_order.get(f.severity, 3), f.row_id))
            for fl in sorted_flags:
                writer.writerow({
                    "row_id": fl.row_id,
                    "severity": fl.severity,
                    "check": fl.check,
                    "message": fl.message,
                    "details": fl.details,
                })
        print(f"Flagged rows saved to {flagged_path} ({len(all_flags)} flags)")

    return len(critical)


def main():
    parser = argparse.ArgumentParser(description="Inspect adapted output against originals")
    parser.add_argument("adapted_csv", help="Path to the adapted output CSV (from Adaption platform)")
    parser.add_argument("original_csv", help="Path to the original seed/training CSV")
    args = parser.parse_args()

    critical_count = run_inspection(args.adapted_csv, args.original_csv)
    sys.exit(1 if critical_count > 0 else 0)


if __name__ == "__main__":
    main()
