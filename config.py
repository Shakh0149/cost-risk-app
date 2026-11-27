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
DECISIONS_LOG_CSV = "logs/participant_decisions.csv"

RANDOM_SEED = 42  # fixed so results are reproducible
