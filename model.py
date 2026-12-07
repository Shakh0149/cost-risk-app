"""
model.py - the quantitative strand (proposal Section 9, answers RQ1 and RQ2).

Steps:
  1. Load contracts and label each one overrun / not overrun (the target).
  2. Temporal split: earlier contracts train, later contracts test.
  3. Historical benchmark: risk = past overrun rate of similar contracts.
  4. Random forest: trained on the same earlier contracts, tuned by
     cross-validation inside the training period only.
  5. Compare both on the later contracts: AUC, and overruns caught / missed /
     false alerts when both are held to the same false-alert rate.
  6. Save the scores the app needs.

Run:  python model.py
"""
import json

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from scipy.stats import binomtest
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder, StandardScaler

import config

# Columns known AT AWARD. Nothing known only after award (final cost, variation
# orders, actual duration...) may be listed here, or the model "cheats" by
# seeing the outcome (data leakage, see Hamdan et al., 2025).
CATEGORICAL = ["scheme_type", "region", "value_band", "procurement_route",
               "design_stage_at_award", "ground_risk_rating", "utilities_diversions"]
NUMERIC = ["award_budget_gbp_m", "planned_duration_months"]


# ---------------------------------------------------------------- 1. Load data
def load_contracts(path=config.CONTRACTS_CSV):
    df = pd.read_csv(path, parse_dates=["award_date"])
    df["utilities_diversions"] = df["utilities_diversions"].astype(str)
    # Cost growth = how far the final cost ended up above the award budget.
    df["cost_growth"] = df["final_cost_gbp_m"] / df["award_budget_gbp_m"] - 1
    # Target: 1 = overrun (growth above the threshold), 0 = not.
    df["overrun"] = (df["cost_growth"] > config.OVERRUN_THRESHOLD).astype(int)
    return df


# ----------------------------------------------------------- 2. Temporal split
def temporal_split(df):
    """Train on contracts awarded before SPLIT_YEAR; test on those after.
    This copies real use: a model built on past contracts, used on new ones."""
    is_train = df["award_date"].dt.year < config.SPLIT_YEAR
    return df[is_train].copy(), df[~is_train].copy()


# ------------------------------------------------------ 3. Historical benchmark
def fit_benchmark(train):
    """Overrun rate of training contracts in each scheme type + value band group.
    Small groups are pulled toward the overall rate (adding 5 'pretend' contracts
    at the overall rate) so a group of 2 contracts cannot give a 0% or 100% risk."""
    overall = train["overrun"].mean()
    prior_weight = 5
    g = train.groupby(config.BENCHMARK_GROUP)["overrun"].agg(["sum", "count"])
    g["rate"] = (g["sum"] + prior_weight * overall) / (g["count"] + prior_weight)
    rates = g["rate"].to_dict()
    # Always key groups by tuples, even when grouping by a single field.
    rates = {k if isinstance(k, tuple) else (k,): v for k, v in rates.items()}
    return rates, overall


def predict_benchmark(df, rates, overall):
    keys = df[config.BENCHMARK_GROUP].itertuples(index=False, name=None)
    # A group never seen in training falls back to the overall training rate.
    return np.array([rates.get(k, overall) for k in keys])


# -------------------------------------------------------------- 4. Random forest
def fit_random_forest(train):
    """One-hot encode the categories (turn each category into a 0/1 column),
    then fit a random forest. A small grid of settings is tried with 5-fold
    cross-validation on the TRAINING contracts only, so the test contracts stay
    unseen until the final evaluation."""
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("num", "passthrough", NUMERIC),
    ])
    pipe = Pipeline([
        ("prep", prep),
        # No class re-weighting: we want the forest's output to read as a
        # probability (e.g. 0.35 = about a 35% chance of overrun) so it can be
        # shown beside the benchmark's overrun rate on the same scale.
        ("rf", RandomForestClassifier(n_estimators=500, random_state=config.RANDOM_SEED)),
    ])
    grid = {
        "rf__max_depth": [3, 5, 8, None],
        "rf__min_samples_leaf": [1, 5, 10],
        "rf__max_features": ["sqrt", 0.5],
    }
    search = GridSearchCV(pipe, grid, scoring="roc_auc", n_jobs=-1,
                          cv=StratifiedKFold(5, shuffle=True, random_state=config.RANDOM_SEED))
    search.fit(train[CATEGORICAL + NUMERIC], train["overrun"])
    return search


# ------------------------------------------------- 5. Matched false-alert rate
def confusion_at(scores, y, threshold):
    """Alert every contract whose risk is at or above the threshold, then count:
    caught = real overruns alerted, missed = real overruns not alerted,
    false alerts = on-budget contracts alerted."""
    alert = scores >= threshold
    caught = int(np.sum(alert & (y == 1)))
    missed = int(np.sum(~alert & (y == 1)))
    false_alerts = int(np.sum(alert & (y == 0)))
    n_neg = int(np.sum(y == 0))
    return {"threshold": float(threshold), "caught": caught, "missed": missed,
            "false_alerts": false_alerts,
            "false_alert_rate": false_alerts / n_neg if n_neg else 0.0,
            "detection_rate": caught / (caught + missed) if caught + missed else 0.0}


def threshold_for_far(scores, y, target_far):
    """Lowest threshold whose false-alert rate does not exceed the target.
    Lower threshold = more alerts = more overruns caught, so this is the most
    sensitive setting allowed. The benchmark gives the same score to every
    contract in a group, so it may not hit the target exactly; the actual rate
    reached is reported alongside."""
    best = np.inf
    for t in np.unique(scores):
        if confusion_at(scores, y, t)["false_alert_rate"] <= target_far:
            best = min(best, t)
    return best


def fit_logistic(train):
    """A simpler statistical model, used only as a sensitivity check: does the
    forest beat an ordinary logistic regression on the same award-stage
    fields? If not, the forest's flexibility is not adding much."""
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("num", StandardScaler(), NUMERIC),   # put numbers on a similar scale
    ])
    pipe = Pipeline([("prep", prep), ("lr", LogisticRegression(max_iter=2000))])
    return pipe.fit(train[CATEGORICAL + NUMERIC], train["overrun"])


# --------------------------------------------- 6. How sure are we? (uncertainty)
def bootstrap_auc(y, s_bench, s_rf, n_boot=config.N_BOOTSTRAP, seed=config.RANDOM_SEED):
    """95% confidence intervals for each AUC and for the DIFFERENCE (forest minus
    benchmark), by bootstrapping: re-draw the test contracts with replacement
    many times and recompute. Overruns and on-budget contracts are re-drawn
    separately so every resample contains both. If the interval for the
    difference includes 0, the test data cannot tell the two approaches apart."""
    rng = np.random.default_rng(seed)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    bench, rf, diff = [], [], []
    for _ in range(n_boot):
        i = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        a_b, a_r = roc_auc_score(y[i], s_bench[i]), roc_auc_score(y[i], s_rf[i])
        bench.append(a_b); rf.append(a_r); diff.append(a_r - a_b)

    def ci(v):
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    diff = np.array(diff)
    return {"benchmark_auc_95ci": ci(bench), "random_forest_auc_95ci": ci(rf),
            "auc_difference": float(roc_auc_score(y, s_rf) - roc_auc_score(y, s_bench)),
            "auc_difference_95ci": ci(diff),
            # Share of resamples where the forest did NOT beat the benchmark.
            "bootstrap_p_rf_not_better": float(np.mean(diff <= 0))}


def mcnemar_caught(y, alert_bench, alert_rf):
    """RQ2 significance: of the real overruns, how many did ONLY the forest
    catch, and how many did ONLY the benchmark catch? Overruns both or neither
    caught say nothing about which is better. If the two approaches were
    equally good, each 'only one caught it' case would be a coin flip, so an
    exact binomial (McNemar) test gives the p-value."""
    over = y == 1
    only_rf = int(np.sum(over & alert_rf & ~alert_bench))
    only_bench = int(np.sum(over & alert_bench & ~alert_rf))
    n = only_rf + only_bench
    p = binomtest(only_rf, n, 0.5).pvalue if n else 1.0
    return {"overruns_caught_only_by_rf": only_rf,
            "overruns_caught_only_by_benchmark": only_bench,
            "caught_by_both": int(np.sum(over & alert_rf & alert_bench)),
            "caught_by_neither": int(np.sum(over & ~alert_rf & ~alert_bench)),
            "mcnemar_exact_p": float(p)}


def calibration_table(y, scores, bins=(0, .1, .2, .3, .4, .5, .6, 1.0001)):
    """Calibration: when an approach says '30% risk', do about 30% of those
    contracts really overrun? Groups test contracts by predicted risk and
    compares the average prediction with the actual overrun rate."""
    band = pd.cut(scores, bins, right=False,
                  labels=[f"{a:.0%}-{min(b, 1):.0%}" for a, b in zip(bins[:-1], bins[1:])])
    t = pd.DataFrame({"band": band, "pred": scores, "y": y}).groupby("band", observed=True)
    return t.agg(contracts=("y", "size"), mean_predicted=("pred", "mean"),
                 actual_overrun_rate=("y", "mean")).reset_index()


def feature_importance(fitted, test):
    """Explainability: which award-stage fields does the forest rely on?
    Permutation importance shuffles one field at a time on the TEST contracts
    and measures how much the AUC drops. A big drop means the forest leans on
    that field; near zero (or negative) means it adds nothing. Whole fields are
    shuffled (not single one-hot columns), so the answer is per field."""
    X = test[CATEGORICAL + NUMERIC]
    r = permutation_importance(fitted, X, test["overrun"], scoring="roc_auc",
                               n_repeats=30, random_state=config.RANDOM_SEED, n_jobs=-1)
    return (pd.DataFrame({"field": X.columns, "auc_drop_mean": r.importances_mean,
                          "auc_drop_sd": r.importances_std})
            .sort_values("auc_drop_mean", ascending=False))


# ------------------------------------------------------------------ 7. Run all
def main():
    df = load_contracts()
    train, test = temporal_split(df)
    y_test = test["overrun"].to_numpy()

    rates, overall = fit_benchmark(train)
    test["benchmark_risk"] = predict_benchmark(test, rates, overall)

    search = fit_random_forest(train)
    test["rf_risk"] = search.predict_proba(test[CATEGORICAL + NUMERIC])[:, 1]

    results = {
        "synthetic_data": config.USING_SYNTHETIC_DATA,
        "settings": {"overrun_threshold": config.OVERRUN_THRESHOLD,
                     "split_year": config.SPLIT_YEAR,
                     "benchmark_group": config.BENCHMARK_GROUP,
                     "matched_false_alert_rate": config.MATCHED_FALSE_ALERT_RATE},
        "n_train": len(train), "n_test": len(test),
        "train_overrun_rate": float(train["overrun"].mean()),
        "test_overrun_rate": float(test["overrun"].mean()),
        "rf_best_settings": search.best_params_,
        "rf_cv_auc_in_training": float(search.best_score_),
    }
    alerts, calib = {}, []
    for name, col in [("benchmark", "benchmark_risk"), ("random_forest", "rf_risk")]:
        s = test[col].to_numpy()
        t = threshold_for_far(s, y_test, config.MATCHED_FALSE_ALERT_RATE)
        alerts[name] = s >= t
        results[name] = {
            "auc": float(roc_auc_score(y_test, s)),                 # RQ1
            "average_precision": float(average_precision_score(y_test, s)),
            # Brier score: average squared gap between predicted risk and what
            # happened (0 = perfect; lower is better). Measures calibration.
            "brier_score": float(brier_score_loss(y_test, s)),
            "at_matched_false_alert_rate": confusion_at(s, y_test, t),  # RQ2
        }
        calib.append(calibration_table(y_test, s).assign(approach=name))

    results["rq1_uncertainty"] = bootstrap_auc(
        y_test, test["benchmark_risk"].to_numpy(), test["rf_risk"].to_numpy())
    results["rq2_significance"] = mcnemar_caught(
        y_test, alerts["benchmark"], alerts["random_forest"])
    pd.concat(calib).to_csv(config.CALIBRATION_CSV, index=False)
    feature_importance(search.best_estimator_, test).to_csv(config.IMPORTANCE_CSV, index=False)

    test.to_csv(config.TEST_SCORES_CSV, index=False)
    pick_app_contracts(test).to_csv(config.APP_CONTRACTS_CSV, index=False)
    with open(config.EVALUATION_JSON, "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(json.dumps(results, indent=2, default=str))


def pick_app_contracts(test):
    """Choose the example contracts participants review (Section 11). Half are
    the contracts where the two approaches disagree most (the interesting
    decisions); the rest are random. They get neutral labels A, B, C... so no
    real contract name is shown."""
    rng = np.random.default_rng(config.RANDOM_SEED)
    test = test.assign(disagreement=(test["rf_risk"] - test["benchmark_risk"]).abs())
    n_dis = config.N_APP_CONTRACTS // 2
    top = test.nlargest(n_dis, "disagreement")
    rest = test.drop(top.index)
    others = rest.loc[rng.choice(rest.index, config.N_APP_CONTRACTS - n_dis, replace=False)]
    chosen = pd.concat([top, others]).sample(frac=1, random_state=config.RANDOM_SEED)
    chosen.insert(0, "label", [f"Contract {chr(65 + i)}" for i in range(len(chosen))])
    return chosen.drop(columns="disagreement")


if __name__ == "__main__":
    main()
