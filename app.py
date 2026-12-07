"""
app.py - the cost-risk review app (proposal Sections 4 and 11, supports RQ3).

Participants:
  1. enter their participant ID and confirm consent,
  2. compare the random forest and benchmark risk for 10 example contracts,
  3. move the alert threshold and see caught / missed overruns and false alerts
     on the historical test contracts,
  4. flag up to 3 contracts for closer cost review, giving a reason for each.
Their choices are saved to logs/participant_decisions.csv.

The layout is designed for phones first (one column, one card per contract)
and also works on a laptop. Participants just open the link; nothing to install.

The password-protected Researcher view is opened by adding ?view=researcher to
the app's address, so participants never see it.

Run:  streamlit run app.py   (after running model.py once)
"""
import json
import os
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import streamlit as st

import config
from decision_log import load_log, remote_enabled, save_decision

st.set_page_config(page_title="Cost-risk review", page_icon="🛣️", layout="centered")  # one narrow column suits phones


# ----------------------------------------------------------------- Load data
@st.cache_data  # read the files once, not on every click
def load_outputs():
    test = pd.read_csv(config.TEST_SCORES_CSV)
    shown = pd.read_csv(config.APP_CONTRACTS_CSV)
    with open(config.EVALUATION_JSON) as f:
        evaluation = json.load(f)
    return test, shown, evaluation


if not os.path.exists(config.APP_CONTRACTS_CSV):
    st.error("Model outputs not found. Run `python model.py` first.")
    st.stop()

test, shown, evaluation = load_outputs()

if config.USING_SYNTHETIC_DATA:
    st.warning("**Sample data only.** Every contract and figure in this app is synthetic "
               "(made up for testing). None are real National Highways contracts.")


def counts_at(scores, y, threshold):
    """Alert every contract at or above the threshold and count the outcomes.
    Same logic as model.confusion_at, repeated here so the app has no
    scikit-learn dependency at run time."""
    alert = scores >= threshold
    return {"caught": int(np.sum(alert & (y == 1))),
            "missed": int(np.sum(~alert & (y == 1))),
            "false_alerts": int(np.sum(alert & (y == 0)))}


def researcher_password():
    """Password comes from Streamlit secrets (online) or an environment
    variable (on your laptop). It is never written in the code."""
    try:
        return st.secrets["RESEARCHER_PASSWORD"]
    except Exception:
        return os.environ.get("RESEARCHER_PASSWORD")


# --------------------------------------------------------- Session state
# st.session_state remembers values between clicks for one participant.
ss = st.session_state
ss.setdefault("stage", "start")           # start -> task -> done
ss.setdefault("thresholds_tried", [])

# The researcher view is reached at <app address>?view=researcher
view = st.query_params.get("view", "participant")


# =================================================================== PARTICIPANT
def participant_view():
    st.title("Cost-risk review")

    # ---- Stage 1: ID and consent ------------------------------------------
    if ss.stage == "start":
        st.write("Thank you for taking part. This task takes about 20 minutes. "
                 "Please do not enter your name: use the participant ID you were given.")
        pid = st.text_input("Participant ID (for example P07)").strip().upper()
        consent = st.checkbox("I have read the participant information sheet and I consent "
                              "to my choices in this task being recorded for the study.")
        if st.button("Start", use_container_width=True, disabled=not (pid and consent)):
            ss.pid = pid
            ss.start_time = time.time()
            ss.stage = "task"
            st.rerun()
        return

    # ---- Stage 3: finished --------------------------------------------------
    if ss.stage == "done":
        st.success("Your choices have been saved. Thank you. Please return to the interview.")
        for w in ss.get("save_warnings", []):
            st.warning(w + " Please tell the researcher.")
        if st.button("Start a new participant"):
            for k in list(ss.keys()):
                del ss[k]
            st.rerun()
        return

    # ---- Stage 2: the task ---------------------------------------------------
    st.caption(f"Participant {ss.pid}")
    st.markdown(
        "Each contract below has **two risk estimates**, both made using only "
        "information available when the contract was awarded:\n"
        "- **Historical benchmark**: the share of past contracts of the same scheme type "
        "and value band that overran.\n"
        "- **Random forest**: a machine-learning model trained on past contracts that "
        "combines all the award-stage details.\n\n"
        f"An *overrun* means a final cost more than {config.OVERRUN_THRESHOLD:.0%} "
        "above the award budget.")

    # -- The alert threshold and its effect on the historical test contracts --
    st.subheader("1. Choose an alert threshold")
    threshold = st.slider("Alert a contract when its estimated risk is at least",
                          min_value=5, max_value=95, value=40, step=5, format="%d%%") / 100
    if not ss.thresholds_tried or ss.thresholds_tried[-1] != threshold:
        ss.thresholds_tried.append(threshold)   # log every threshold they try

    y = test["overrun"].to_numpy()
    st.write(f"What this threshold would have done on **{len(test)} later historical contracts** "
             f"({int(y.sum())} of which overran):")
    # A small 3-column table fits a phone screen better than six big numbers.
    summary = []
    for name, key in [("Benchmark", "benchmark_risk"), ("Random forest", "rf_risk")]:
        c = counts_at(test[key].to_numpy(), y, threshold)
        summary.append({"Approach": name, "Caught": c["caught"],
                        "Missed": c["missed"], "False alerts": c["false_alerts"]})
    st.table(pd.DataFrame(summary).set_index("Approach"))  # plain table, no toolbar

    # -- The example contracts: one card each (readable on a phone) ------------
    st.subheader(f"2. Review the {len(shown)} contracts")
    st.write(f"You have time to review **up to {config.REVIEW_BUDGET}** contracts more closely. "
             "Tick the ones you would choose and say why.")
    flagged = [lab for lab in shown["label"] if ss.get(f"flag_{lab}")]
    budget_used = len(flagged) >= config.REVIEW_BUDGET

    for _, c in shown.iterrows():
        lab = c["label"]
        with st.container(border=True):
            st.markdown(f"**{lab}** · {c['scheme_type']} · £{c['award_budget_gbp_m']:.1f}m")
            for name, key in [("Benchmark", "benchmark_risk"), ("Random forest", "rf_risk")]:
                risk = float(c[key])
                alert = " ⚠️ alert" if risk >= threshold else ""
                st.progress(risk, text=f"{name}: {risk:.0%}{alert}")
            # The real outcome (overran or not) is deliberately NOT shown.
            with st.expander("Contract details"):
                st.markdown(
                    f"- Region: {c['region']}\n"
                    f"- Value band: {c['value_band']}\n"
                    f"- Procurement route: {c['procurement_route']}\n"
                    f"- Design stage at award: {c['design_stage_at_award']}\n"
                    f"- Ground risk: {c['ground_risk_rating']}\n"
                    f"- Utilities diversions: {'Yes' if str(c['utilities_diversions']) == 'True' else 'No'}\n"
                    f"- Planned duration: {c['planned_duration_months']} months")
            # Once the budget is used up, the other tick boxes are disabled.
            st.checkbox("Flag for closer review", key=f"flag_{lab}",
                        disabled=budget_used and lab not in flagged)
            if lab in flagged:
                st.text_area(f"Why did you flag {lab}?", key=f"reason_{lab}")

    # -- Submit -------------------------------------------------------------------
    st.subheader("3. Submit")
    reasons = {lab: ss.get(f"reason_{lab}", "").strip() for lab in flagged}
    missing = [lab for lab in flagged if not reasons[lab]]
    st.write(f"Flagged: {', '.join(flagged) if flagged else 'none yet'} "
             f"({len(flagged)} of {config.REVIEW_BUDGET})")
    if st.button("Submit my choices", type="primary", use_container_width=True,
                 disabled=not flagged or bool(missing)):
        ids = shown.set_index("label")["contract_id"]
        row = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "participant_id": ss.pid,
            "seconds_on_task": round(time.time() - ss.start_time),
            "threshold_at_submit": threshold,
            "thresholds_tried": ";".join(f"{t:.2f}" for t in ss.thresholds_tried),
            "n_threshold_changes": len(ss.thresholds_tried) - 1,
            "flagged_labels": ";".join(flagged),
            "flagged_contract_ids": ";".join(ids[lab] for lab in flagged),
        }
        for i in range(config.REVIEW_BUDGET):
            row[f"reason_{i + 1}"] = reasons[flagged[i]] if i < len(flagged) else ""
        ss.save_warnings = save_decision(row)
        ss.stage = "done"
        st.rerun()
    if missing:
        st.caption("Add a short reason for each flagged contract to submit.")


# ==================================================================== RESEARCHER
def researcher_view():
    st.title("Researcher view")
    expected = researcher_password()
    if not expected:
        st.error("No researcher password set. Add RESEARCHER_PASSWORD to Streamlit secrets "
                 "or as an environment variable (see README.md).")
        return
    if st.text_input("Password", type="password") != expected:
        return

    st.subheader("RQ1 and RQ2: performance on later contracts")
    s = evaluation["settings"]
    st.write(f"Trained on {evaluation['n_train']} contracts awarded before {s['split_year']}, "
             f"tested on {evaluation['n_test']} awarded from {s['split_year']} "
             f"(test overrun rate {evaluation['test_overrun_rate']:.0%}). "
             f"Both approaches held to a false-alert rate of at most "
             f"{s['matched_false_alert_rate']:.0%}.")
    rows = []
    for key, name in [("benchmark", "Historical benchmark"), ("random_forest", "Random forest")]:
        r, m = evaluation[key], evaluation[key]["at_matched_false_alert_rate"]
        rows.append({"Approach": name, "AUC": round(r["auc"], 3),
                     "Average precision": round(r["average_precision"], 3),
                     "Threshold used": f"{m['threshold']:.0%}",
                     "Overruns caught": m["caught"], "Overruns missed": m["missed"],
                     "False alerts": m["false_alerts"],
                     "Actual false-alert rate": f"{m['false_alert_rate']:.0%}"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    # -- How sure are we? (added by model.py; older outputs may not have it) --
    u, sig = evaluation.get("rq1_uncertainty"), evaluation.get("rq2_significance")
    if u and sig:
        lo, hi = u["auc_difference_95ci"]
        st.markdown(
            f"**RQ1 uncertainty.** Benchmark AUC 95% CI "
            f"{u['benchmark_auc_95ci'][0]:.2f} to {u['benchmark_auc_95ci'][1]:.2f}; "
            f"random forest {u['random_forest_auc_95ci'][0]:.2f} to "
            f"{u['random_forest_auc_95ci'][1]:.2f}. Difference (forest minus benchmark) "
            f"{u['auc_difference']:+.3f}, 95% CI {lo:+.3f} to {hi:+.3f}"
            + (" — includes 0, so the test data cannot separate the two."
               if lo <= 0 <= hi else "."))
        st.markdown(
            f"**RQ2 significance.** At the matched false-alert rate, "
            f"{sig['overruns_caught_only_by_rf']} overruns were caught only by the forest and "
            f"{sig['overruns_caught_only_by_benchmark']} only by the benchmark "
            f"(exact McNemar p = {sig['mcnemar_exact_p']:.3f}).")
        st.markdown(
            f"**Calibration (Brier score, lower is better).** Benchmark "
            f"{evaluation['benchmark']['brier_score']:.3f}, random forest "
            f"{evaluation['random_forest']['brier_score']:.3f}.")
        if os.path.exists(config.CALIBRATION_CSV):
            cal = pd.read_csv(config.CALIBRATION_CSV)
            with st.expander("Calibration table: predicted vs actual overrun rate"):
                st.dataframe(cal, hide_index=True, use_container_width=True)

    if os.path.exists(config.IMPORTANCE_CSV):
        st.subheader("What drives the random forest?")
        imp = pd.read_csv(config.IMPORTANCE_CSV)
        st.write("Permutation importance on the test contracts: how much the forest's AUC "
                 "drops when one award-stage field is shuffled. Bigger = the forest relies "
                 "on it more; around 0 = no help.")
        st.bar_chart(imp.set_index("field")["auc_drop_mean"], horizontal=True,
                     x_label="Drop in AUC", y_label="")

    st.subheader("Participant decisions")
    st.caption("Permanent copy: private GitHub repository." if remote_enabled() else
               "Only a temporary local copy is kept. Download the log after every session, "
               "or set up the permanent copy (README.md).")
    log = load_log()
    dummy_path = "data/dummy/dummy_participant_decisions.csv"
    if os.path.exists(dummy_path) and st.checkbox(
            "Preview with dummy participants (SYNTHETIC test data, not real)"):
        st.error("Showing SYNTHETIC dummy participants made up for testing. Do not report.")
        log = pd.read_csv(dummy_path)
    if log is not None:
        st.write(f"{len(log)} submissions so far.")
        st.dataframe(log, hide_index=True, use_container_width=True)
        st.download_button("Download decision log (CSV)", log.to_csv(index=False),
                           "participant_decisions.csv", "text/csv")
    else:
        st.info("No submissions yet.")
    st.download_button("Download test-contract scores (CSV)", test.to_csv(index=False),
                       "test_scores.csv", "text/csv")


if view == "researcher":
    researcher_view()
else:
    participant_view()
