"""Automated checks that the pipeline does what the dissertation says it does.
Run:  pytest   (from the project folder)"""
import numpy as np
import pandas as pd
import pytest

import check_data
import config
import model


@pytest.fixture(scope="module")
def data():
    df = model.load_contracts()
    train, test = model.temporal_split(df)
    return df, train, test


def test_no_outcome_fields_used_as_inputs():
    """Data leakage guard: nothing known only after award is a model input."""
    inputs = set(model.CATEGORICAL + model.NUMERIC)
    assert not inputs & {"final_cost_gbp_m", "cost_growth", "overrun", "contract_id"}


def test_overrun_label_matches_threshold(data):
    df, _, _ = data
    growth = df["final_cost_gbp_m"] / df["award_budget_gbp_m"] - 1
    assert (df["overrun"] == (growth > config.OVERRUN_THRESHOLD)).all()


def test_temporal_split_has_no_overlap(data):
    _, train, test = data
    assert train["award_date"].max() < test["award_date"].min()
    assert train["award_date"].dt.year.max() < config.SPLIT_YEAR <= test["award_date"].dt.year.min()


def test_benchmark_is_smoothed_and_handles_unseen_groups(data):
    _, train, test = data
    rates, overall = model.fit_benchmark(train)
    assert all(0 < r < 1 for r in rates.values())
    unseen = test.head(1).copy()
    unseen["scheme_type"] = "Never seen before"
    assert model.predict_benchmark(unseen, rates, overall)[0] == pytest.approx(overall)


def test_benchmark_works_with_single_grouping_field(data, monkeypatch):
    _, train, test = data
    monkeypatch.setattr(config, "BENCHMARK_GROUP", ["scheme_type"])
    rates, overall = model.fit_benchmark(train)
    preds = model.predict_benchmark(test, rates, overall)
    assert len(set(np.round(preds, 6))) > 1   # not all falling back to the overall rate


def test_matched_threshold_respects_false_alert_rate():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 300)
    s = rng.random(300) * 0.5 + y * 0.3
    t = model.threshold_for_far(s, y, 0.2)
    c = model.confusion_at(s, y, t)
    assert c["false_alert_rate"] <= 0.2
    assert c["caught"] + c["missed"] == y.sum()


def test_mcnemar_counts_add_up():
    y = np.array([1, 1, 1, 1, 0, 0])
    a = np.array([1, 0, 1, 0, 1, 0], bool)
    b = np.array([1, 1, 0, 0, 0, 0], bool)
    r = model.mcnemar_caught(y, a, b)
    assert (r["overruns_caught_only_by_rf"], r["overruns_caught_only_by_benchmark"],
            r["caught_by_both"], r["caught_by_neither"]) == (1, 1, 1, 1)
    assert r["mcnemar_exact_p"] == pytest.approx(1.0)


def test_bootstrap_interval_contains_point_estimate(data):
    _, _, test = data
    y = test["overrun"].to_numpy()
    s1, s2 = np.linspace(0, 1, len(y)), y * 0.5 + 0.25
    r = model.bootstrap_auc(y, s1, s2, n_boot=200)
    lo, hi = r["auc_difference_95ci"]
    assert lo <= r["auc_difference"] <= hi


def test_app_contracts_are_relabelled(data):
    _, _, test = data
    test = test.assign(benchmark_risk=0.3, rf_risk=np.linspace(0, 1, len(test)))
    shown = model.pick_app_contracts(test)
    assert len(shown) == config.N_APP_CONTRACTS
    assert shown["label"].tolist() == [f"Contract {chr(65 + i)}" for i in range(len(shown))]


def test_data_check_sample_is_plan_a():
    _, plan = check_data.check(config.CONTRACTS_CSV)
    assert plan == "A"


def test_data_check_flags_leaky_columns_and_small_files(tmp_path):
    df = pd.read_csv(config.CONTRACTS_CSV).head(50)
    df["variation_orders_gbp_m"] = 1.0
    p = tmp_path / "small.csv"
    df.to_csv(p, index=False)
    lines, plan = check_data.check(str(p))
    assert plan == "B"
    assert any("variation_orders_gbp_m" in line for line in lines)


def test_data_check_missing_file_is_plan_c():
    _, plan = check_data.check("does/not/exist.csv")
    assert plan == "C"


def test_dummy_participants_are_clearly_synthetic():
    import make_dummy_participants as mdp
    mdp.main()
    log = pd.read_csv(mdp.LOG)
    assert len(log) == mdp.N
    assert log["participant_id"].str.startswith("DUMMY-").all()
    # Same columns as the real app log, so the analysis can be tested on it.
    assert {"participant_id", "flagged_labels", "thresholds_tried", "reason_1"} <= set(log.columns)
    assert (log["flagged_labels"].str.count(";") + 1 == config.REVIEW_BUDGET).all()
    import glob
    for f in glob.glob("data/dummy/transcripts/*.txt"):
        assert open(f).read().startswith("SYNTHETIC")


def test_analysis_runs_on_dummy_log():
    import analyse_decisions as ad
    log = pd.read_csv("data/dummy/dummy_participant_decisions.csv")
    table, top_rf, top_bm = ad.summarise(log, pd.read_csv(config.APP_CONTRACTS_CSV))
    assert len(table) == len(log) and len(top_rf) == config.REVIEW_BUDGET
    assert table["overlap_with_forest_top3"].between(0, 3).all()
