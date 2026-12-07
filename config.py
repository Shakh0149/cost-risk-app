"""
config.py - every research setting in one place.

Change these values here (not inside the other files) when you decide the
final definitions in Section 3 of your proposal. Everything else reads them.
"""

# --- Section 3 decisions (PLACEHOLDERS until you confirm them) ---------------

# A contract counts as an "overrun" when its final cost is more than this
# fraction above its award budget. 0.10 means "more than 10% over budget".
OVERRUN_THRESHOLD = 0.10

# Temporal split: contracts awarded BEFORE this year train the models,
# contracts awarded in or after it are the later "test" contracts (RQ1, RQ2).
SPLIT_YEAR = 2021

# The two fields the historical benchmark groups contracts by. Its risk for a
# new contract = the past overrun rate of training contracts in the same group.
BENCHMARK_GROUP = ["scheme_type", "value_band"]

# The false-alert rate both approaches are matched at for RQ2.
# 0.20 = each approach may wrongly flag up to 20% of the non-overrun contracts.
MATCHED_FALSE_ALERT_RATE = 0.20

# --- Week 2 data go/no-go (poster: Plan A / B / C) ---------------------------
# Plan A (full test) needs at least this many usable contracts AND overruns.
GO_MIN_CONTRACTS = 150
GO_MIN_OVERRUNS = 40
# Below this many overruns in the later (test) contracts, RQ1/RQ2 results will
# be too uncertain to compare the two approaches with any confidence.
MIN_TEST_OVERRUNS = 15

# --- Prototype test settings (Section 11) ------------------------------------

N_APP_CONTRACTS = 10   # example contracts each participant reviews
REVIEW_BUDGET = 3      # how many they may flag for closer cost review

# --- Files -------------------------------------------------------------------

# Point this at your real contract CSV once you have one. It must have the same
# columns as the sample file (see README.md).
CONTRACTS_CSV = "data/contracts_sample.csv"
USING_SYNTHETIC_DATA = True   # set to False when CONTRACTS_CSV is real data

TEST_SCORES_CSV = "outputs/test_scores.csv"       # every test contract + both risks
APP_CONTRACTS_CSV = "outputs/app_contracts.csv"   # the 10 shown in the app
EVALUATION_JSON = "outputs/evaluation.json"       # RQ1/RQ2 results
CALIBRATION_CSV = "outputs/calibration.csv"       # predicted vs actual overrun rate
SENSITIVITY_CSV = "outputs/sensitivity.csv"       # results under other settings
IMPORTANCE_CSV = "outputs/feature_importance.csv"  # what drives the forest
DATA_CHECK_MD = "outputs/data_check.md"           # report from check_data.py
DECISIONS_LOG_CSV = "logs/participant_decisions.csv"

N_BOOTSTRAP = 2000  # resamples for the 95% confidence intervals (RQ1)

RANDOM_SEED = 42  # fixed so results are reproducible
