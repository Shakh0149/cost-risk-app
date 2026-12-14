"""Run the real app headlessly and complete the participant task once."""
import pandas as pd
from streamlit.testing.v1 import AppTest

import config

CONTRACTS, INSIGHTS = "📋\nContracts", "📊\nInsights"


def _start(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DECISIONS_LOG_CSV", str(tmp_path / "d.csv"))
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    _give_consent(at)
    at.text_input[0].input("p99").run()
    at.button[0].click().run()
    assert not at.exception
    return at


def _button(at, label):
    return [b for b in at.button if b.label == label][0]


def _give_consent(at):
    at.checkbox(key="consent_1").check().run()
    at.checkbox(key="consent_2").check().run()
    _button(at, LAUNCH).click().run()


LAUNCH = "I Consent — Launch Prototype"


def test_consent_screen_gates_the_prototype():
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    # Both boxes start unticked and the prototype is not reachable yet.
    assert not at.checkbox(key="consent_1").value and not at.checkbox(key="consent_2").value
    assert _button(at, LAUNCH).disabled
    assert not at.text_input  # no participant ID box, no task
    at.checkbox(key="consent_1").check().run()
    assert _button(at, LAUNCH).disabled  # one box is not enough
    at.checkbox(key="consent_2").check().run()
    assert not _button(at, LAUNCH).disabled
    _button(at, LAUNCH).click().run()
    assert any(t.label.startswith("Participant ID") for t in at.text_input)


def test_decline_and_exit_records_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DECISIONS_LOG_CSV", str(tmp_path / "d.csv"))
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    _button(at, "Decline and Exit").click().run()
    assert not at.exception
    assert any("Nothing has been recorded" in m.value for m in at.markdown)
    assert not at.text_input
    _button(at, "Return to the welcome screen").click().run()
    assert _button(at, LAUNCH).disabled  # back to the consent screen, boxes cleared
    assert not (tmp_path / "d.csv").exists()


def test_participant_can_complete_task(monkeypatch, tmp_path):
    at = _start(tmp_path, monkeypatch)
    # Insights tab: try two thresholds (each one is logged).
    at.radio(key="nav").set_value(INSIGHTS).run()
    at.slider(key="thr_w").set_value(30).run()
    at.slider(key="thr_w").set_value(50).run()
    # Contracts tab: flag three contracts, then give a reason for each.
    at.radio(key="nav").set_value(CONTRACTS).run()
    for i in range(config.REVIEW_BUDGET):
        flags = [c for c in at.checkbox if c.label.endswith("Flag for closer review")]
        flags[i].check().run()
    # A fourth flag is not allowed (review budget).
    flags = [c for c in at.checkbox if c.label.endswith("Flag for closer review")]
    assert sum(c.disabled for c in flags) == len(flags) - config.REVIEW_BUDGET
    for ta in at.text_area:
        ta.input("High ground risk at outline design").run()
    # Flags survive switching tabs.
    at.radio(key="nav").set_value("🏠\nHome").run()
    at.radio(key="nav").set_value(CONTRACTS).run()
    submit = [b for b in at.button if b.label == "Submit my choices"][0]
    assert not submit.disabled
    submit.click().run()
    assert not at.exception
    log = pd.read_csv(config.DECISIONS_LOG_CSV)
    r = log.loc[0]
    assert r["participant_id"] == "P99"
    assert len(r["flagged_labels"].split(";")) == config.REVIEW_BUDGET
    assert r["thresholds_tried"] == "0.40;0.30;0.50" and r["threshold_at_submit"] == 0.5
    assert r["reason_1"] == "High ground risk at outline design"
    # Debrief, then "end session" clears every temporary input and returns to consent.
    assert any("Thank you for taking part" in m.value for m in at.markdown)
    _button(at, "End session and clear my inputs").click().run()
    assert not at.exception
    assert "pid" not in at.session_state and "flags" not in at.session_state
    assert _button(at, LAUNCH).disabled


def test_participant_can_stop_early(monkeypatch, tmp_path):
    at = _start(tmp_path, monkeypatch)
    at.radio(key="nav").set_value("👤\nProfile").run()
    _button(at, "End session without submitting").click().run()
    assert not at.exception
    assert any("Nothing from this session was submitted" in m.value for m in at.markdown)
    assert not (tmp_path / "d.csv").exists()


def test_submit_needs_reasons(monkeypatch, tmp_path):
    at = _start(tmp_path, monkeypatch)
    at.radio(key="nav").set_value(CONTRACTS).run()
    [c for c in at.checkbox if c.label.endswith("Flag for closer review")][0].check().run()
    submit = [b for b in at.button if b.label == "Submit my choices"][0]
    assert submit.disabled


def test_researcher_view_needs_password(monkeypatch):
    monkeypatch.setenv("RESEARCHER_PASSWORD", "secret")
    at = AppTest.from_file("../app.py", default_timeout=60)
    at.query_params["view"] = "researcher"
    at.run()
    assert not at.exception
    assert not any("RQ1" in h.value for h in at.subheader)
    at.text_input[0].input("secret").run()
    assert any("RQ1" in h.value for h in at.subheader)
    assert not at.exception
