"""
make_sample_data.py - creates SYNTHETIC (made-up) contract records.

Why: access to real National Highways contract data is not yet confirmed
(proposal Section 9). This script produces realistic-looking sample data so the
model and app can be built and tested now. NONE of these contracts are real.
When real data arrives, skip this script and point config.CONTRACTS_CSV at it.

Each row is one completed contract. Only the columns marked "known at award"
may be used for prediction; final_cost_gbp_m is used ONLY to work out whether
the contract overran (the target), because it is not known at award.
"""
import numpy as np
import pandas as pd

import config

rng = np.random.default_rng(config.RANDOM_SEED)
N = 420  # number of synthetic contracts

SCHEME_TYPES = ["Junction improvement", "Widening", "New link road / bypass",
                "Smart motorway", "Safety scheme", "Renewal"]
REGIONS = ["North West", "North East", "Yorkshire & Humber", "Midlands",
           "East", "South East", "South West"]
ROUTES = ["Framework call-off", "Design and build", "Early contractor involvement"]
DESIGN_STAGES = ["Outline", "Preliminary", "Detailed"]
GROUND_RISK = ["Low", "Medium", "High"]

# Typical award budget (in GBP millions) per scheme type, used as a log-normal centre
TYPICAL_BUDGET = {"Junction improvement": 25, "Widening": 90,
                  "New link road / bypass": 140, "Smart motorway": 200,
                  "Safety scheme": 6, "Renewal": 12}


def value_band(budget_m):
    """Turn a budget into the value band a project team would record."""
    if budget_m < 10:
        return "Under 10m"
    if budget_m < 50:
        return "10m to 50m"
    if budget_m < 200:
        return "50m to 200m"
    return "Over 200m"


rows = []
for i in range(N):
    scheme = rng.choice(SCHEME_TYPES)
    budget = float(np.round(rng.lognormal(np.log(TYPICAL_BUDGET[scheme]), 0.6), 1))
    award_date = pd.Timestamp("2012-01-01") + pd.Timedelta(days=int(rng.integers(0, 365 * 12.5)))
    route = rng.choice(ROUTES, p=[0.45, 0.35, 0.20])
    design = rng.choice(DESIGN_STAGES, p=[0.25, 0.45, 0.30])
    ground = rng.choice(GROUND_RISK, p=[0.4, 0.4, 0.2])
    utilities = bool(rng.random() < 0.35)
    duration = int(np.clip(rng.normal(8 + 6 * np.log1p(budget), 6), 3, 72))

    # --- Hidden "true" overrun process (the models never see this formula) ---
    # It mixes a group effect the benchmark can learn with interactions only a
    # flexible model like random forest can pick up (e.g. outline design AND
    # high ground risk together are much worse than either alone).
    logit = -1.4
    logit += {"Smart motorway": 0.6, "New link road / bypass": 0.5, "Widening": 0.2,
              "Junction improvement": 0.0, "Renewal": -0.4, "Safety scheme": -0.6}[scheme]
    logit += {"Outline": 0.5, "Preliminary": 0.1, "Detailed": -0.4}[design]
    logit += {"Low": -0.3, "Medium": 0.1, "High": 0.4}[ground]
    if design == "Outline" and ground == "High":
        logit += 1.2
    if utilities and duration > 30:
        logit += 0.9
    if route == "Early contractor involvement":
        logit -= 0.5
    if award_date.year >= 2020:  # e.g. inflation pressure on later contracts
        logit += 0.3
    p_overrun = 1 / (1 + np.exp(-logit))

    if rng.random() < p_overrun:
        change = rng.uniform(0.11, 0.6)      # overran: 11% to 60% above budget
    else:
        change = rng.uniform(-0.08, 0.10)    # on or near budget
    final_cost = float(np.round(budget * (1 + change), 1))

    rows.append({
        "contract_id": f"SYN-{i + 1:04d}",
        "award_date": award_date.date().isoformat(),        # known at award
        "scheme_type": scheme,                               # known at award
        "region": rng.choice(REGIONS),                       # known at award
        "award_budget_gbp_m": budget,                        # known at award
        "value_band": value_band(budget),                    # known at award
        "procurement_route": route,                          # known at award
        "design_stage_at_award": design,                     # known at award
        "ground_risk_rating": ground,                        # known at award
        "utilities_diversions": utilities,                   # known at award
        "planned_duration_months": duration,                 # known at award
        "final_cost_gbp_m": final_cost,                      # ONLY known after completion
    })

df = pd.DataFrame(rows).sort_values("award_date").reset_index(drop=True)
df.to_csv(config.CONTRACTS_CSV, index=False)
print(f"Wrote {len(df)} SYNTHETIC contracts to {config.CONTRACTS_CSV}")
