"""
check_data.py - is this contract file good enough to answer RQ1 and RQ2?

Run it on any contract CSV the moment you receive it (week 2 go/no-go):

    python check_data.py                      # checks CONTRACTS_CSV in config.py
    python check_data.py path/to/contracts.csv

It checks, in plain language:
  1. the columns the model needs are there and readable,
  2. no column could leak the outcome (anything only known after award),
  3. how many contracts are usable and how many overran,
  4. how many fall either side of the temporal split,
and then says which plan applies: A (full test), B (exploratory) or C (none).
The report is printed and saved to outputs/data_check.md for your appendix.
Nothing in the data file is changed.
"""
import os
import re
import sys

import pandas as pd

import config

ID_AND_DATES = ["contract_id", "award_date"]
AWARD_STAGE = ["scheme_type", "region", "award_budget_gbp_m", "value_band",
               "procurement_route", "design_stage_at_award", "ground_risk_rating",
               "utilities_diversions", "planned_duration_months"]
OUTCOME = ["final_cost_gbp_m"]
REQUIRED = ID_AND_DATES + AWARD_STAGE + OUTCOME
NUMBERS = ["award_budget_gbp_m", "planned_duration_months", "final_cost_gbp_m"]

# Words that suggest a column was only known AFTER award. If such a column
# were given to a model it would "see the answer" (data leakage).
LEAKY_WORDS = r"final|actual|outturn|variation|change.?order|claim|completion|" \
              r"settle|overrun|cost.?growth|delay|extension|compensation"


def check(path):
    """Return (report lines, plan letter)."""
    out = [f"# Data check: `{path}`", ""]
    problems, warnings = [], []

    if not os.path.exists(path):
        return out + [f"File not found: {path}"], "C"
    df = pd.read_csv(path)
    out.append(f"Rows in file: **{len(df)}**")

    # ---- 1. Columns the model needs ---------------------------------------
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        problems.append("Missing columns: " + ", ".join(missing) +
                        ". Rename them to match README.md, or edit CATEGORICAL / "
                        "NUMERIC in model.py if your data has different award-stage fields.")

    # ---- 2. Leakage ---------------------------------------------------------
    extra = [c for c in df.columns if c not in REQUIRED]
    leaky = [c for c in extra if re.search(LEAKY_WORDS, c, re.I)]
    if leaky:
        warnings.append("These extra columns look like they were only known after award and "
                        "must NOT be used as model inputs: " + ", ".join(leaky))
    other = [c for c in extra if c not in leaky]
    if other:
        warnings.append("Extra columns not used by the model (fine, but check none were "
                        "recorded after award): " + ", ".join(other))

    if missing and any(c in missing for c in ["award_date", "award_budget_gbp_m",
                                              "final_cost_gbp_m"]):
        out += ["", "## Problems", *[f"- {p}" for p in problems]]
        return out + ["", "## Decision", "**Plan C**: the file cannot give an overrun label "
                      "(needs award date, award budget and final cost)."], "C"

    # ---- 3. Usable rows -----------------------------------------------------
    df["award_date"] = pd.to_datetime(df["award_date"], errors="coerce")
    for c in [c for c in NUMBERS if c in df.columns]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    reasons = {
        "no readable award date": df["award_date"].isna(),
        "no award budget, or budget not above 0": ~(df["award_budget_gbp_m"] > 0),
        "no final cost (contract not finished?)": df["final_cost_gbp_m"].isna(),
    }
    bad = pd.Series(False, index=df.index)
    for why, mask in reasons.items():
        if mask.sum():
            warnings.append(f"{int(mask.sum())} rows dropped: {why}.")
        bad |= mask
    if "contract_id" in df.columns:
        dup = df["contract_id"].duplicated(keep=False) & df["contract_id"].notna()
        if dup.sum():
            warnings.append(f"{int(dup.sum())} rows share a contract_id with another row. "
                            "Check whether these are the same contract recorded twice.")
    for c in [c for c in AWARD_STAGE if c in df.columns]:
        n = int(df.loc[~bad, c].isna().sum())
        if n:
            warnings.append(f"{n} usable rows have no value for `{c}` (decide how to "
                            "handle these before modelling, e.g. an 'Unknown' category).")

    ok = df[~bad].copy()
    growth = ok["final_cost_gbp_m"] / ok["award_budget_gbp_m"] - 1
    ok["overrun"] = growth > config.OVERRUN_THRESHOLD
    extreme = int(((growth > 3) | (growth < -0.5)).sum())
    if extreme:
        warnings.append(f"{extreme} contracts have cost growth above +300% or below -50%. "
                        "Check these are not unit errors (e.g. £ vs £m) or scope changes.")

    n, k = len(ok), int(ok["overrun"].sum())
    train = ok[ok["award_date"].dt.year < config.SPLIT_YEAR]
    test = ok[ok["award_date"].dt.year >= config.SPLIT_YEAR]
    k_test = int(test["overrun"].sum())

    out += ["", "## Summary",
            f"- Usable contracts: **{n}**",
            f"- Overruns (final cost more than {config.OVERRUN_THRESHOLD:.0%} above award "
            f"budget): **{k}** ({k / n:.0%} of usable)" if n else "- Overruns: 0",
            f"- Award dates: {ok['award_date'].min():%Y-%m-%d} to "
            f"{ok['award_date'].max():%Y-%m-%d}" if n else "- Award dates: none",
            f"- Training (awarded before {config.SPLIT_YEAR}): {len(train)} contracts, "
            f"{int(train['overrun'].sum())} overruns",
            f"- Test (awarded {config.SPLIT_YEAR} or later): {len(test)} contracts, "
            f"{k_test} overruns",
            f"- Median cost growth: {growth.median():+.1%}" if n else ""]

    if n and k_test < config.MIN_TEST_OVERRUNS:
        warnings.append(f"Only {k_test} overruns in the test period (under "
                        f"{config.MIN_TEST_OVERRUNS}). Consider an earlier SPLIT_YEAR in "
                        "config.py, and expect wide confidence intervals.")
    if n and (len(train) == 0 or len(test) == 0):
        problems.append(f"No contracts on one side of SPLIT_YEAR ({config.SPLIT_YEAR}). "
                        "Change SPLIT_YEAR in config.py so both periods have contracts.")
    if n and len(train) and train["overrun"].nunique() < 2:
        problems.append("Training contracts are all overruns or all on budget, so no model "
                        "can be trained.")

    # ---- 4. Decision --------------------------------------------------------
    if n >= config.GO_MIN_CONTRACTS and k >= config.GO_MIN_OVERRUNS:
        plan = "A"
        why = "enough contracts and overruns for the full random forest vs benchmark test."
    elif n > 0 and k > 0:
        plan = "B"
        why = (f"fewer than {config.GO_MIN_CONTRACTS} contracts or "
               f"{config.GO_MIN_OVERRUNS} overruns. Run the pipeline as an exploratory "
               "analysis and report results with wide uncertainty.")
    else:
        plan = "C"
        why = "no usable overrun data. Agree a revised scope with your supervisor."

    if problems:
        why += " Fix the problems listed above before running model.py."
        out += ["", "## Problems (must fix)", *[f"- {p}" for p in problems]]
    if warnings:
        out += ["", "## Warnings (check)", *[f"- {w}" for w in warnings]]
    out += ["", "## Decision", f"**Plan {plan}**: {why}"]
    if config.USING_SYNTHETIC_DATA and path == config.CONTRACTS_CSV:
        out += ["", "_Note: config.py says this is synthetic data._"]
    return out, plan


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else config.CONTRACTS_CSV
    lines, plan = check(path)
    report = "\n".join(lines) + "\n"
    print(report)
    os.makedirs(os.path.dirname(config.DATA_CHECK_MD), exist_ok=True)
    with open(config.DATA_CHECK_MD, "w") as f:
        f.write(report)
    return plan


if __name__ == "__main__":
    main()
