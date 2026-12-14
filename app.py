"""
app.py - the cost-risk review app (proposal Sections 4 and 11, supports RQ3).

Participants:
  0. read the research ethics and consent screen (consent.py) and tick both
     consent boxes; nothing else in the app is reachable until they do,
  1. enter their participant ID,
  2. compare the random forest and benchmark risk for 10 example contracts,
  3. move the alert threshold and see caught / missed overruns and false alerts
     on the historical test contracts,
  4. flag up to 3 contracts for closer cost review, giving a reason for each.
Their choices are saved to logs/participant_decisions.csv (only on Submit).
  5. see a thank-you and debrief screen, with an option to end the session
     and clear everything they entered from the browser session.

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
import consent
import ui
from decision_log import load_log, remote_enabled, save_decision

st.set_page_config(page_title="Roadsight · Cost-risk review", page_icon="🛣️", layout="centered")  # one narrow column suits phones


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
ss.setdefault("stage", "consent")         # consent -> start -> task -> done (or declined)
ss.setdefault("thresholds_tried", [])

# The researcher view is reached at <app address>?view=researcher
view = st.query_params.get("view", "participant")
ui.inject_css(app_shell=view != "researcher")
if config.USING_SYNTHETIC_DATA:
    ui.sample_banner()


# =================================================================== PARTICIPANT
# The participant side looks and behaves like a phone app: a splash screen,
# an onboarding screen (ID + consent), then four tabs in a bottom bar.
# The research task is unchanged: one alert threshold (every value tried is
# logged), 10 contract cards with both risk scores, up to REVIEW_BUDGET flags,
# a reason for each, and one row in the decision log on submit.
TABS = ["🏠\nHome", "📋\nContracts", "📊\nInsights", "👤\nProfile"]


def _set_threshold():
    ss.threshold = ss.thr_w / 100
    if not ss.thresholds_tried or ss.thresholds_tried[-1] != ss.threshold:
        ss.thresholds_tried.append(ss.threshold)   # log every threshold they try


def _toggle_flag(lab):
    on = ss[f"flag_{lab}"]
    if on and lab not in ss.flags:
        ss.flags.append(lab)
    if not on and lab in ss.flags:
        ss.flags.remove(lab)


def _save_reason(lab):
    ss.reasons[lab] = ss[f"reason_{lab}"]


def _go(tab):
    ss.nav = tab


def onboarding():
    if not ss.get("splashed"):
        ui.splash()
        ss.splashed = True
    ui.landing(len(test), len(shown))
    # Consent was already given on the consent screen, so it is not asked again here.
    pid = st.text_input("Participant ID (for example P07)").strip().upper()
    if st.button("Start reviewing  →", use_container_width=True, disabled=not pid):
        ss.pid = pid
        ss.start_time = time.time()
        ss.stage = "task"
        ss.nav = TABS[0]
        st.rerun()


def home_tab():
    ui.progress_ring(len(ss.flags), config.REVIEW_BUDGET, ss.pid)
    ui.screen_title("Your task", "Three steps. About 20 minutes.")
    tried = len(ss.thresholds_tried) > 1
    ui.todo("🎚️", "Set your alert threshold", "See what each engine would catch.", tried)
    if not tried:
        st.button("Open Insights  →", key="go_ins", on_click=_go, args=(TABS[2],),
                  use_container_width=True)
    full = len(ss.flags) >= config.REVIEW_BUDGET
    ui.todo("📋", f"Flag {config.REVIEW_BUDGET} contracts",
            f"{len(ss.flags)} of {config.REVIEW_BUDGET} flagged so far.", full)
    if not full:
        st.button("Review contracts  →", key="go_con", on_click=_go, args=(TABS[1],),
                  use_container_width=True)
    ready = ready_to_submit()
    ui.todo("🚀", "Submit your choices", "Sends your flags and reasons to the researcher.", False)
    submit_button("home")
    if not ready and full:
        st.caption("Add a reason for each flagged contract (Contracts tab) to submit.")


def contracts_tab():
    ui.screen_title("Contracts", f"Flag the {config.REVIEW_BUDGET} that most deserve a closer "
                                 "cost review, and say why.")
    ui.threshold_chip(ss.threshold)
    ui.approach_key()
    st.caption(f"An overrun means a final cost more than {config.OVERRUN_THRESHOLD:.0%} above the "
               "award budget. Change the threshold in Insights.")
    budget_used = len(ss.flags) >= config.REVIEW_BUDGET
    for _, c in shown.iterrows():
        lab = c["label"]
        with st.container(border=True):
            # Award-stage details only. The real outcome (overran or not) is NOT shown.
            details = [f"📍 {c['region']}", f"🏗️ {c['procurement_route']}",
                       f"📐 {c['design_stage_at_award']} design",
                       f"🪨 {c['ground_risk_rating']} ground risk",
                       "🔌 Utilities diversions" if str(c['utilities_diversions']) == 'True'
                       else "🔌 No utilities diversions",
                       f"⏱️ {c['planned_duration_months']} months", f"💷 {c['value_band']}"]
            st.markdown(ui.contract_card_html(lab, c["scheme_type"], c["award_budget_gbp_m"],
                                              float(c["benchmark_risk"]), float(c["rf_risk"]),
                                              ss.threshold, details), unsafe_allow_html=True)
            key = f"flag_{lab}"
            if key not in ss:
                ss[key] = lab in ss.flags
            # Once the review budget is used up, the other tick boxes are disabled.
            st.checkbox("🚩 Flag for closer review", key=key, on_change=_toggle_flag, args=(lab,),
                        disabled=budget_used and lab not in ss.flags)
            if lab in ss.flags:
                rkey = f"reason_{lab}"
                if rkey not in ss:
                    ss[rkey] = ss.reasons.get(lab, "")
                st.text_area(f"Why did you flag {lab}?", key=rkey, on_change=_save_reason,
                             args=(lab,))
    st.progress(len(ss.flags) / config.REVIEW_BUDGET,
                text=f"🚩 Flagged {len(ss.flags)} of {config.REVIEW_BUDGET}: "
                     f"{', '.join(ss.flags) if ss.flags else 'none yet'}")
    submit_button("contracts")


def insights_tab():
    ui.screen_title("Insights", "Move the threshold and watch what each engine would have done "
                                f"on {len(test)} later historical contracts.")
    if "thr_w" not in ss:
        ss.thr_w = int(round(ss.threshold * 100))
    st.slider("Alert a contract when its estimated risk is at least", min_value=5, max_value=95,
              step=5, format="%d%%", key="thr_w", on_change=_set_threshold)
    y = test["overrun"].to_numpy()
    st.caption(f"{int(y.sum())} of these {len(test)} contracts really overran.")
    for name, key, colour in [("Historical benchmark", "benchmark_risk", ui.BENCH),
                              ("Random forest", "rf_risk", ui.RF)]:
        ui.outcome_tiles(name, colour, counts_at(test[key].to_numpy(), y, ss.threshold))
    ui.approach_key()


def profile_tab():
    mins = (time.time() - ss.start_time) / 60
    ui.profile_card(ss.pid, [("Participant ID", ss.pid), ("Consent", "Given ✓"),
                             ("Time in task", f"{mins:.0f} min"),
                             ("Alert threshold", f"{ss.threshold:.0%}"),
                             ("Thresholds tried", str(len(ss.thresholds_tried))),
                             ("Contracts flagged", f"{len(ss.flags)} of {config.REVIEW_BUDGET}")])
    ui.screen_title("About this study")
    st.markdown(
        '<p style="color:#c9d0f2;font-size:.88rem">This app is part of an MSc dissertation '
        'comparing a random forest with a historical benchmark for predicting cost overruns at '
        'contract award on road improvement projects in England. Only your participant ID and '
        'your choices are recorded, and only when you press Submit. No names are '
        'collected.</p>', unsafe_allow_html=True)
    ui.screen_title("Stop taking part")
    st.caption("You can stop at any time without giving a reason. Ending now records nothing "
               "from this session.")
    if st.button("End session without submitting", use_container_width=True, key="end_early"):
        end_session(stage="ended")


def ready_to_submit():
    return bool(ss.flags) and all(ss.reasons.get(lab, "").strip() for lab in ss.flags)


def submit_button(where):
    if st.button("Submit my choices", type="primary", use_container_width=True,
                 key=f"submit_{where}", disabled=not ready_to_submit()):
        ids = shown.set_index("label")["contract_id"]
        flagged = list(ss.flags)
        row = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "participant_id": ss.pid,
            "seconds_on_task": round(time.time() - ss.start_time),
            "threshold_at_submit": ss.threshold,
            "thresholds_tried": ";".join(f"{t:.2f}" for t in ss.thresholds_tried),
            "n_threshold_changes": len(ss.thresholds_tried) - 1,
            "flagged_labels": ";".join(flagged),
            "flagged_contract_ids": ";".join(ids[lab] for lab in flagged),
        }
        for i in range(config.REVIEW_BUDGET):
            row[f"reason_{i + 1}"] = ss.reasons[flagged[i]].strip() if i < len(flagged) else ""
        ss.save_warnings = save_decision(row)
        ss.stage = "done"
        st.rerun()


def end_session(stage="consent"):
    """Clear every temporary input (participant ID, threshold, flags, reasons,
    consent ticks) from this browser session. Already-submitted choices are not
    affected: they are research data, handled as the information sheet says."""
    for k in list(ss.keys()):
        if k != "splashed":
            del ss[k]
    ss.stage = stage
    st.rerun()


def participant_view():
    consent.inject_css()
    if ss.stage != "task" and ss.get("top_for") != ss.stage:   # new screen opens at the top
        ss.top_for = ss.stage
        ui.scroll_to_top()
    if ss.stage == "consent":
        choice = consent.consent_screen()
        if choice == "consent":
            ss.stage = "start"
            st.rerun()
        elif choice == "decline":
            end_session(stage="declined")
        return

    if ss.stage == "declined":
        if consent.declined_screen():
            end_session()
        return

    if ss.stage == "ended":           # left early from the Profile tab
        consent.debrief(submitted=False)
        if st.button("Return to the welcome screen", use_container_width=True):
            end_session()
        return


    ss.setdefault("threshold", 0.40)
    ss.setdefault("flags", [])
    ss.setdefault("reasons", {})
    if not ss.thresholds_tried:
        ss.thresholds_tried.append(ss.threshold)

    if ss.stage == "start":
        onboarding()
        return

    if ss.stage == "done":
        ui.top_bar(ss.pid[:3])
        if not ss.get("celebrated"):
            st.balloons()
            ss.celebrated = True
        ui.done_screen()
        for w in ss.get("save_warnings", []):
            st.warning(w + " Please tell the researcher.")
        consent.debrief(submitted=True)
        if st.button("End session and clear my inputs", type="primary",
                     use_container_width=True, key="end_session"):
            end_session()
        return

    ui.top_bar(ss.pid[:3])
    ss.setdefault("nav", TABS[0])
    tab = ss.nav
    if ss.get("last_tab") != tab:          # new screen: start at the top
        ss.last_tab = tab
        ui.scroll_to_top()
    {TABS[0]: home_tab, TABS[1]: contracts_tab, TABS[2]: insights_tab, TABS[3]: profile_tab}[tab]()
    st.radio("Navigation", TABS, key="nav", horizontal=True, label_visibility="collapsed")


# ==================================================================== RESEARCHER
def researcher_view():
    ui.mini_header("Researcher console", "RQ1 and RQ2 results, explainability and participant decisions")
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
    b, f = evaluation["benchmark"], evaluation["random_forest"]
    bm, fm = b["at_matched_false_alert_rate"], f["at_matched_false_alert_rate"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🔵 Benchmark AUC", f"{b['auc']:.2f}")
    c2.metric("🟠 Forest AUC", f"{f['auc']:.2f}", f"{f['auc'] - b['auc']:+.2f} vs benchmark")
    c3.metric("✅ Caught: benchmark", bm["caught"])
    c4.metric("✅ Caught: forest", fm["caught"], f"{fm['caught'] - bm['caught']:+d}")

    u, sig = evaluation.get("rq1_uncertainty"), evaluation.get("rq2_significance")
    if u:
        st.markdown("**AUC with 95% confidence intervals** (dashed line = guessing)")
        st.altair_chart(ui.auc_interval_chart([
            {"approach": "Historical benchmark", "auc": b["auc"],
             "lo": u["benchmark_auc_95ci"][0], "hi": u["benchmark_auc_95ci"][1]},
            {"approach": "Random forest", "auc": f["auc"],
             "lo": u["random_forest_auc_95ci"][0], "hi": u["random_forest_auc_95ci"][1]},
        ]), use_container_width=True)
        lo, hi = u["auc_difference_95ci"]
        (st.warning if lo <= 0 <= hi else st.success)(
            f"Difference (forest minus benchmark) {u['auc_difference']:+.3f}, "
            f"95% CI {lo:+.3f} to {hi:+.3f}"
            + (": includes 0, so the test data cannot separate the two." if lo <= 0 <= hi
               else ": excludes 0."))

    st.markdown(f"**At the matched false-alert rate ({s['matched_false_alert_rate']:.0%})**")
    st.altair_chart(ui.matched_rate_chart([
        {"approach": "Historical benchmark", "Caught": bm["caught"], "Missed": bm["missed"],
         "False alerts": bm["false_alerts"]},
        {"approach": "Random forest", "Caught": fm["caught"], "Missed": fm["missed"],
         "False alerts": fm["false_alerts"]},
    ]), use_container_width=True)
    if sig:
        st.markdown(
            f"**RQ2 significance.** {sig['overruns_caught_only_by_rf']} overruns were caught "
            f"only by the forest and {sig['overruns_caught_only_by_benchmark']} only by the "
            f"benchmark (exact McNemar p = {sig['mcnemar_exact_p']:.3f}).")

    rows = []
    for key, name in [("benchmark", "Historical benchmark"), ("random_forest", "Random forest")]:
        r, m = evaluation[key], evaluation[key]["at_matched_false_alert_rate"]
        rows.append({"Approach": name, "AUC": round(r["auc"], 3),
                     "Average precision": round(r["average_precision"], 3),
                     "Brier score": round(r.get("brier_score", float("nan")), 3),
                     "Threshold used": f"{m['threshold']:.0%}",
                     "Overruns caught": m["caught"], "Overruns missed": m["missed"],
                     "False alerts": m["false_alerts"],
                     "Actual false-alert rate": f"{m['false_alert_rate']:.0%}"})
    with st.expander("Results table"):
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    if os.path.exists(config.CALIBRATION_CSV):
        st.subheader("Calibration: does a 30% risk mean 30%?")
        st.caption("Points on the dashed line are well calibrated. Brier score (lower is "
                   f"better): benchmark {b.get('brier_score', float('nan')):.3f}, "
                   f"forest {f.get('brier_score', float('nan')):.3f}.")
        cal = pd.read_csv(config.CALIBRATION_CSV)
        st.altair_chart(ui.calibration_chart(cal), use_container_width=True)
        with st.expander("Calibration table"):
            st.dataframe(cal, hide_index=True, use_container_width=True)

    if os.path.exists(config.SENSITIVITY_CSV):
        st.subheader("Sensitivity: do the results hold under other settings?")
        sens = pd.read_csv(config.SENSITIVITY_CSV)
        st.altair_chart(ui.sensitivity_chart(sens), use_container_width=True)
        with st.expander("Sensitivity table"):
            st.dataframe(sens, hide_index=True, use_container_width=True)

    if os.path.exists(config.IMPORTANCE_CSV):
        st.subheader("What drives the random forest?")
        imp = pd.read_csv(config.IMPORTANCE_CSV)
        st.caption("Permutation importance on the test contracts: how much the forest's AUC "
                   "drops when one award-stage field is shuffled. Bigger = the forest relies "
                   "on it more; around 0 = no help.")
        st.altair_chart(ui.importance_chart(imp), use_container_width=True)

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
    if log is not None and len(log):
        c1, c2, c3 = st.columns(3)
        c1.metric("👥 Submissions", len(log))
        c2.metric("⏱️ Median minutes", f"{log['seconds_on_task'].median() / 60:.1f}")
        c3.metric("🎚️ Median threshold", f"{log['threshold_at_submit'].astype(float).median():.0%}")
        st.altair_chart(ui.flag_count_chart(log), use_container_width=True)
        with st.expander("Decision log"):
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
ui.footer()
