"""Run the real app headlessly and complete the participant task once."""
import pandas as pd
from streamlit.testing.v1 import AppTest

import config

CONTRACTS, INSIGHTS = "📋\nContracts", "📊\nInsights"


def _start(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DECISIONS_LOG_CSV", str(tmp_path / "d.csv"))
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    at.text_input[0].input("p99").run()
    at.checkbox[0].check().run()
    at.button[0].click().run()
    assert not at.exception
    return at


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
