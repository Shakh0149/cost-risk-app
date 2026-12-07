"""
make_dummy_participants.py - SYNTHETIC participants, for testing only.

!!! NONE OF THIS IS REAL DATA. NEVER REPORT IT AS RESULTS. !!!

Creates, in data/dummy/ (kept apart from real logs in logs/):
  * dummy_participant_decisions.csv - 30 made-up participant sessions in exactly
    the format the app writes, so you can test the researcher view,
    analyse_decisions.py and your analysis steps before real testing.
  * transcripts/DUMMY-xx.txt - 6 short made-up interview transcripts so you
    can practise coding and thematic analysis (Braun and Clarke) in advance.

Every participant ID starts with "DUMMY-" and every file says SYNTHETIC, so
they cannot be mistaken for, or mixed with, real participants. Using
fabricated participant data as findings would be research misconduct.

Run:  python make_dummy_participants.py
"""
import os
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

import config

OUT_DIR = "data/dummy"
LOG = os.path.join(OUT_DIR, "dummy_participant_decisions.csv")
N = 30
BANNER = "SYNTHETIC TEST DATA - made up by a script, not a real participant. Do not report."

# Four made-up decision styles, so the dummy data has some variety to analyse.
STYLES = {
    "follows_forest": 0.35,       # flags the highest random-forest risks
    "follows_benchmark": 0.20,    # flags the highest benchmark risks
    "own_judgement": 0.30,        # flags on design stage / ground risk / utilities
    "mixed": 0.15,                # some of each
}


def reason_for(c, style, rng):
    bits = []
    if style in ("follows_forest", "mixed") and c["rf_risk"] >= c["benchmark_risk"]:
        bits.append(f"model gives {c['rf_risk']:.0%}, higher than the benchmark")
    if style in ("follows_benchmark", "mixed"):
        bits.append(f"past {c['scheme_type'].lower()} schemes of this size often overran")
    if c["design_stage_at_award"] in ("Outline", "Preliminary"):
        bits.append(f"only {c['design_stage_at_award'].lower()} design at award")
    if c["ground_risk_rating"] == "High":
        bits.append("high ground risk")
    if str(c["utilities_diversions"]) == "True":
        bits.append("utilities diversions are a known problem")
    if c["award_budget_gbp_m"] > 150:
        bits.append("large budget, so an overrun matters more")
    if not bits:
        bits.append("gut feeling, nothing obvious")
    rng.shuffle(bits)
    return "; ".join(bits[: rng.integers(1, 3)]).capitalize()


def pick(shown, style, rng):
    s = shown.copy()
    own = ((s["design_stage_at_award"] != "Detailed").astype(int)
           + (s["ground_risk_rating"] == "High").astype(int)
           + (s["utilities_diversions"].astype(str) == "True").astype(int))
    score = {"follows_forest": s["rf_risk"], "follows_benchmark": s["benchmark_risk"],
             "own_judgement": own + rng.random(len(s)) * 0.5,
             "mixed": s["rf_risk"] + s["benchmark_risk"] + own * 0.1}[style]
    score = score + rng.normal(0, 0.05, len(s))   # people are not perfectly consistent
    return s.loc[score.sort_values(ascending=False).index[: config.REVIEW_BUDGET]]


def make_logs(rng):
    shown = pd.read_csv(config.APP_CONTRACTS_CSV)
    start = datetime(2027, 2, 1, 9, 0, tzinfo=timezone.utc)
    rows, styles = [], []
    for i in range(N):
        style = rng.choice(list(STYLES), p=list(STYLES.values()))
        styles.append(style)
        tried = [0.40]
        for _ in range(rng.poisson(3)):
            tried.append(float(np.clip(tried[-1] + rng.choice([-0.1, -0.05, 0.05, 0.1]), 0.05, 0.95)))
        chosen = pick(shown, style, rng)
        row = {
            "timestamp_utc": (start + timedelta(days=int(i // 3), hours=int(i % 3) * 2,
                                                minutes=int(rng.integers(0, 50)))).isoformat(),
            "participant_id": f"DUMMY-{i + 1:02d}",
            "seconds_on_task": int(np.clip(rng.normal(14 * 60, 4 * 60), 300, 1800)),
            "threshold_at_submit": round(tried[-1], 2),
            "thresholds_tried": ";".join(f"{t:.2f}" for t in tried),
            "n_threshold_changes": len(tried) - 1,
            "flagged_labels": ";".join(chosen["label"]),
            "flagged_contract_ids": ";".join(chosen["contract_id"]),
        }
        for k, (_, c) in enumerate(chosen.iterrows()):
            row[f"reason_{k + 1}"] = reason_for(c, style, rng)
        rows.append(row)
    pd.DataFrame(rows).to_csv(LOG, index=False)
    return styles


# --- Made-up interview answers, grouped by TAM ideas, for coding practice ----
ANSWERS = {
    "Q1. What did you think the tool was for?": {
        "follows_forest": "It gives you an early warning on which contracts are likely to go over, so you know where to spend review time.",
        "follows_benchmark": "Spotting risky schemes, I suppose. Though we already have a feel for which scheme types run over.",
        "own_judgement": "A second opinion, really. I looked at the risk numbers but mostly I looked at the contract details.",
        "mixed": "Helping a cost team decide where to look first when there are too many contracts to check properly.",
    },
    "Q2. How useful were the two risk estimates?": {
        "follows_forest": "The model one was more useful because it changed contract by contract. The benchmark was the same for every smart motorway.",
        "follows_benchmark": "I trusted the benchmark more because I can see where it comes from. The model number I couldn't really check.",
        "own_judgement": "Useful as a prompt, but neither told me why. Contract D had high ground risk and both scores were low, which made me doubt them.",
        "mixed": "When they agreed I felt confident. When they disagreed, like on Contract F, that was the interesting one to look at.",
    },
    "Q3. Was the app easy to use?": {
        "follows_forest": "Very easy, I did it on my phone on the train. The slider was quite fun.",
        "follows_benchmark": "Easy enough. I didn't really understand the caught and missed table at first.",
        "own_judgement": "Fine. I'd want the details open by default rather than hidden in a drop-down.",
        "mixed": "Yes. Being limited to three made me actually think about it.",
    },
    "Q4. How did you choose the alert threshold?": {
        "follows_forest": "I moved it until the model caught more overruns without too many false alerts. About 35 felt right.",
        "follows_benchmark": "I left it where it was mostly. I wasn't sure what a good number was.",
        "own_judgement": "I tried a few, but honestly the threshold didn't change which ones I picked.",
        "mixed": "I lowered it because missing an overrun costs more than an extra review.",
    },
    "Q5. Would you use something like this at work? What would stop you?": {
        "follows_forest": "Yes, if it was in our normal systems. I'd need to know what data it was trained on.",
        "follows_benchmark": "Maybe for reporting. I'd worry about being blamed if I ignored a high score and it overran.",
        "own_judgement": "Only alongside engineering judgement. Commercial people would want to see the reasons, not just a percentage.",
        "mixed": "Yes, at tender review stage. The data quality on our side would be the problem, not the tool.",
    },
}


def make_transcripts(styles):
    tdir = os.path.join(OUT_DIR, "transcripts")
    os.makedirs(tdir, exist_ok=True)
    done, used = 0, set()
    for want in ["follows_forest", "follows_benchmark", "own_judgement", "mixed",
                 "follows_forest", "own_judgement"]:
        i = next(k for k, s in enumerate(styles) if s == want and k not in used)
        used.add(i)
        pid = f"DUMMY-{i + 1:02d}"
        lines = [BANNER, "", f"Interview transcript: {pid} (synthetic, about 5 minutes)", ""]
        for q, by_style in ANSWERS.items():
            lines += [f"Interviewer: {q.split('. ', 1)[1]}", f"{pid}: {by_style[want]}", ""]
        lines.append(BANNER)
        with open(os.path.join(tdir, f"{pid}.txt"), "w") as f:
            f.write("\n".join(lines) + "\n")
        done += 1
    return done


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rng = np.random.default_rng(config.RANDOM_SEED)
    styles = make_logs(rng)
    n_t = make_transcripts(styles)
    with open(os.path.join(OUT_DIR, "README.md"), "w") as f:
        f.write(f"# {BANNER}\n\nThese {N} participants and {n_t} interview transcripts were made up "
                "by `make_dummy_participants.py` to test the app's researcher view and to practise "
                "analysis. They are **not** findings and must **not** appear in the dissertation "
                "results, appendices or poster as if real. Delete this folder before real testing "
                "if you prefer.\n")
    print(f"Wrote {LOG} ({N} SYNTHETIC participants) and {n_t} SYNTHETIC transcripts.")


if __name__ == "__main__":
    main()
