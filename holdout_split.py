#!/usr/bin/env python3
"""
Stratified held-out split for chinese-american-elder-fraud-qa.

Carves ~30 rows from seed_rows.csv into a held-out evaluation set,
stratified across label, target_demographic, and context_type.

Outputs:
  - training_rows.csv   (~200+ rows for platform upload)
  - holdout_rows.csv    (~30 rows for post-platform evaluation)
  - split_report.txt    (distribution comparison)

Usage:
    python holdout_split.py seed_rows.csv
    python holdout_split.py seed_rows.csv --holdout-size 35
"""

import argparse
import csv
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HOLDOUT_DEFAULT = 30
SEED = 42  # reproducible split

# Stratification axes — each held-out row is bucketed by this composite key
def strat_key(row):
    return (
        row.get("label", "").strip(),
        row.get("target_demographic", "").strip(),
        row.get("context_type", "").strip(),
    )


def load_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(rows, path, fieldnames):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def stratified_split(rows, holdout_size, rng):
    """
    Proportional stratified sampling by (label, target_demographic, context_type).
    Guarantees at least 1 row per stratum if the stratum has ≥2 rows.
    """
    # Group rows by stratum
    buckets = defaultdict(list)
    for row in rows:
        buckets[strat_key(row)].append(row)

    holdout = []
    training = []

    # First pass: guarantee ≥1 per stratum (if stratum has ≥2 rows)
    guaranteed = []
    remaining_buckets = {}
    for key, bucket in buckets.items():
        rng.shuffle(bucket)
        if len(bucket) >= 2:
            guaranteed.append(bucket[0])
            remaining_buckets[key] = bucket[1:]
        else:
            # Singleton stratum — keep in training (can't afford to hold out)
            remaining_buckets[key] = bucket

    # If guaranteed already exceeds budget, trim proportionally
    if len(guaranteed) > holdout_size:
        rng.shuffle(guaranteed)
        holdout = guaranteed[:holdout_size]
        # Put the rest back
        for row in guaranteed[holdout_size:]:
            remaining_buckets[strat_key(row)].append(row)
    else:
        holdout = list(guaranteed)

    # Second pass: fill remaining budget proportionally from each stratum
    budget_left = holdout_size - len(holdout)
    if budget_left > 0:
        # Pool all remaining rows
        pool = []
        for key, bucket in remaining_buckets.items():
            for row in bucket:
                pool.append((key, row))
        rng.shuffle(pool)

        # Proportional fill — pick from largest strata first
        strata_sizes = Counter(k for k, _ in pool)
        total_pool = len(pool)
        picks_per_stratum = {}
        for key, count in strata_sizes.items():
            picks_per_stratum[key] = max(0, round(count / total_pool * budget_left))

        # Adjust rounding to match budget
        total_picks = sum(picks_per_stratum.values())
        if total_picks > budget_left:
            # Trim from largest
            for key in sorted(picks_per_stratum, key=picks_per_stratum.get, reverse=True):
                if total_picks <= budget_left:
                    break
                picks_per_stratum[key] -= 1
                total_picks -= 1
        elif total_picks < budget_left:
            # Add to largest
            for key in sorted(picks_per_stratum, key=picks_per_stratum.get, reverse=True):
                if total_picks >= budget_left:
                    break
                picks_per_stratum[key] += 1
                total_picks += 1

        # Now pick from pool
        picked_per_stratum = Counter()
        for key, row in pool:
            if picked_per_stratum[key] < picks_per_stratum.get(key, 0):
                holdout.append(row)
                picked_per_stratum[key] += 1
            else:
                training.append(row)

    else:
        # No more budget — everything remaining goes to training
        for key, bucket in remaining_buckets.items():
            training.extend(bucket)

    # Collect any remaining rows not yet assigned
    holdout_ids = {r["id"] for r in holdout}
    for row in rows:
        if row["id"] not in holdout_ids and row not in training:
            training.append(row)

    # Sort both sets by id for deterministic output
    holdout.sort(key=lambda r: r.get("id", ""))
    training.sort(key=lambda r: r.get("id", ""))

    return training, holdout


def print_report(all_rows, training, holdout, out_path):
    """Print and save a distribution comparison report."""
    lines = []

    def log(s=""):
        lines.append(s)
        print(s)

    log("=" * 60)
    log("HOLDOUT SPLIT REPORT")
    log("=" * 60)
    log(f"Total rows:    {len(all_rows)}")
    log(f"Training rows: {len(training)}")
    log(f"Held-out rows: {len(holdout)}")
    log()

    # Compare distributions across key axes
    for col_name in ["label", "target_demographic", "context_type", "category"]:
        log(f"--- {col_name} ---")
        all_counts = Counter(r.get(col_name, "").strip() for r in all_rows)
        train_counts = Counter(r.get(col_name, "").strip() for r in training)
        hold_counts = Counter(r.get(col_name, "").strip() for r in holdout)

        all_vals = sorted(all_counts.keys())
        log(f"  {'Value':<30} {'All':>6} {'Train':>6} {'Held':>6}  {'All%':>5} {'Train%':>6} {'Held%':>6}")
        for val in all_vals:
            a = all_counts[val]
            t = train_counts.get(val, 0)
            h = hold_counts.get(val, 0)
            ap = a / len(all_rows) * 100
            tp = t / len(training) * 100 if training else 0
            hp = h / len(holdout) * 100 if holdout else 0
            log(f"  {val:<30} {a:>6} {t:>6} {h:>6}  {ap:>4.0f}% {tp:>5.0f}% {hp:>5.0f}%")
        log()

    # List held-out IDs
    log("--- Held-out row IDs ---")
    for r in holdout:
        log(f"  {r['id']:<12} {r.get('label',''):<10} {r.get('target_demographic',''):<25} {r.get('sub_type','')}")
    log()

    # Sub_type coverage in held-out
    log("--- Sub_type coverage in held-out ---")
    hold_sub = Counter(r.get("sub_type", "").strip() for r in holdout)
    for st, count in sorted(hold_sub.items()):
        log(f"  {st:<45} {count}")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    log()
    log(f"Report saved to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Stratified held-out split")
    parser.add_argument("csv_path", help="Path to seed_rows.csv")
    parser.add_argument("--holdout-size", type=int, default=HOLDOUT_DEFAULT,
                        help=f"Number of held-out rows (default {HOLDOUT_DEFAULT})")
    parser.add_argument("--seed", type=int, default=SEED,
                        help=f"Random seed (default {SEED})")
    args = parser.parse_args()

    path = Path(args.csv_path)
    if not path.exists():
        print(f"File not found: {args.csv_path}")
        sys.exit(1)

    rows = load_csv(path)
    print(f"Loaded {len(rows)} rows from {path}")

    rng = random.Random(args.seed)
    training, holdout = stratified_split(rows, args.holdout_size, rng)

    fieldnames = list(rows[0].keys())
    out_dir = path.parent

    train_path = out_dir / "training_rows.csv"
    hold_path = out_dir / "holdout_rows.csv"
    report_path = out_dir / "split_report.txt"

    write_csv(training, train_path, fieldnames)
    write_csv(holdout, hold_path, fieldnames)

    print(f"Wrote {len(training)} training rows to {train_path}")
    print(f"Wrote {len(holdout)} held-out rows to {hold_path}")

    print_report(rows, training, holdout, report_path)


if __name__ == "__main__":
    main()
