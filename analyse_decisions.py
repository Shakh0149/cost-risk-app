"""
analyse_decisions.py - summarise what participants did in the app (RQ3).

For each participant it works out how many of their flagged contracts were
among the top-3 by the random forest and among the top-3 by the benchmark,
so you can see whose risk estimate people actually followed, and compare
that with what they say in interview. It also summarises how much they
explored the threshold and which words come up in their reasons.

    python analyse_decisions.py                          # real log
    python analyse_decisions.py data/dummy/dummy_participant_decisions.csv

Writes outputs/decision_summary.csv (one row per participant) and prints an
overview. If any participant ID starts with DUMMY-, the output says SYNTHETIC
and is saved in data/dummy/ instead.
"""
import re
import sys
from collections import Counter

import pandas as pd

import config

SUMMARY_CSV = "outputs/decision_summary.csv"
THEME_WORDS = {
    "design stage": r"design",
    "ground risk": r"ground",
    "utilities": r"utilit",
    "budget / size": r"budget|large",
    "model score": r"model|forest",
    "past schemes (benchmark)": r"past|benchmark|history",
    "gut feeling": r"gut|feel",
}


def summarise(log, shown):
    top_rf = set(shown.nlargest(config.REVIEW_BUDGET, "rf_risk")["label"])
    top_bm = set(shown.nlargest(config.REVIEW_BUDGET, "benchmark_risk")["label"])
    rows = []
    for _, r in log.iterrows():
        flagged = set(str(r["flagged_labels"]).split(";"))
        rows.append({"participant_id": r["participant_id"],
                     "n_flagged": len(flagged),
                     "overlap_with_forest_top3": len(flagged & top_rf),
                     "overlap_with_benchmark_top3": len(flagged & top_bm),
                     "threshold_at_submit": r["threshold_at_submit"],
                     "n_threshold_changes": r["n_threshold_changes"],
                     "minutes_on_task": round(r["seconds_on_task"] / 60, 1)})
    return pd.DataFrame(rows), top_rf, top_bm


def reason_themes(log):
    text = " ".join(str(log[c].fillna("").str.cat(sep=" "))
                    for c in log.columns if c.startswith("reason_")).lower()
    return Counter({k: len(re.findall(p, text)) for k, p in THEME_WORDS.items()})


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else config.DECISIONS_LOG_CSV
    log = pd.read_csv(path)
    shown = pd.read_csv(config.APP_CONTRACTS_CSV)
    synthetic = log["participant_id"].astype(str).str.startswith("DUMMY-").any()
    table, top_rf, top_bm = summarise(log, shown)
    # Dummy results are kept beside the dummy data, never in outputs/.
    out = "data/dummy/decision_summary_SYNTHETIC.csv" if synthetic else SUMMARY_CSV
    table.to_csv(out, index=False)

    if synthetic:
        print("!!! SYNTHETIC TEST DATA: practice only, do not report !!!\n")
    print(f"{len(table)} participants. Forest top 3: {sorted(top_rf)}; "
          f"benchmark top 3: {sorted(top_bm)}.")
    print(f"Mean overlap with forest top 3:    {table['overlap_with_forest_top3'].mean():.2f} of 3")
    print(f"Mean overlap with benchmark top 3: {table['overlap_with_benchmark_top3'].mean():.2f} of 3")
    print(f"Median threshold at submit: {table['threshold_at_submit'].median():.0%}; "
          f"median threshold changes: {table['n_threshold_changes'].median():.0f}; "
          f"median minutes: {table['minutes_on_task'].median():.1f}")
    counts = Counter(lab for s in log["flagged_labels"] for lab in str(s).split(";"))
    print("Times each contract was flagged:",
          ", ".join(f"{k[-1]}={v}" for k, v in sorted(counts.items())))
    print("Words in reasons (starting point for coding, not a thematic analysis):",
          ", ".join(f"{k} {v}" for k, v in reason_themes(log).most_common()))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
