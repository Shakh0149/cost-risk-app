"""
sensitivity.py - do the RQ1/RQ2 conclusions survive different reasonable choices?

Examiners often ask "what if you had defined an overrun differently?" or
"what if you had split the years elsewhere?". This script re-runs the whole
comparison under several alternative settings and puts the results in one
table (outputs/sensitivity.csv). It also adds a logistic regression, a
simpler statistical model, so you can see whether the random forest's extra
flexibility adds anything.

The main results in outputs/evaluation.json are NOT changed.

Run:  python sensitivity.py   (takes a few minutes)
"""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import config
import model

# Each scenario changes ONE setting from config.py; everything else stays the same.
SCENARIOS = [
    ("Main analysis", {}),
    ("Overrun = more than 5% over budget", {"OVERRUN_THRESHOLD": 0.05}),
    ("Overrun = more than 20% over budget", {"OVERRUN_THRESHOLD": 0.20}),
    ("Split one year earlier", {"SPLIT_YEAR": config.SPLIT_YEAR - 1}),
    ("Split one year later", {"SPLIT_YEAR": config.SPLIT_YEAR + 1}),
    ("Benchmark grouped by scheme type only", {"BENCHMARK_GROUP": ["scheme_type"]}),
    ("Matched false-alert rate 10%", {"MATCHED_FALSE_ALERT_RATE": 0.10}),
]


def run_scenario(changes):
    original = {k: getattr(config, k) for k in changes}
    for k, v in changes.items():
        setattr(config, k, v)
    try:
        df = model.load_contracts()
        train, test = model.temporal_split(df)
        y = test["overrun"].to_numpy()
        if len(set(y)) < 2 or train["overrun"].nunique() < 2:
            return [{"note": "not enough overruns and on-budget contracts in both periods"}]
        rates, overall = model.fit_benchmark(train)
        X = test[model.CATEGORICAL + model.NUMERIC]
        scores = {
            "Historical benchmark": model.predict_benchmark(test, rates, overall),
            "Random forest": model.fit_random_forest(train).predict_proba(X)[:, 1],
            "Logistic regression": model.fit_logistic(train).predict_proba(X)[:, 1],
        }
        rows = []
        for name, s in scores.items():
            t = model.threshold_for_far(s, y, config.MATCHED_FALSE_ALERT_RATE)
            c = model.confusion_at(s, y, t)
            rows.append({"approach": name, "n_train": len(train), "n_test": len(test),
                         "test_overruns": int(y.sum()),
                         "auc": round(roc_auc_score(y, s), 3),
                         "caught": c["caught"], "missed": c["missed"],
                         "false_alerts": c["false_alerts"],
                         "actual_false_alert_rate": round(c["false_alert_rate"], 3)})
        return rows
    finally:
        for k, v in original.items():
            setattr(config, k, v)


def main():
    out = []
    for label, changes in SCENARIOS:
        print(f"Running: {label} ...", flush=True)
        for r in run_scenario(changes):
            out.append({"scenario": label, **r})
    table = pd.DataFrame(out)
    table.to_csv(config.SENSITIVITY_CSV, index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(table.to_string(index=False))


if __name__ == "__main__":
    np.random.seed(config.RANDOM_SEED)
    main()
