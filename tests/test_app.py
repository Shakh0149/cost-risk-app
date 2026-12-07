"""Run the real app headlessly and complete the participant task once."""
from streamlit.testing.v1 import AppTest

import config


def test_participant_can_complete_task(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DECISIONS_LOG_CSV", str(tmp_path / "d.csv"))
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    at.text_input[0].input("p99").run()
    at.checkbox[0].check().run()
    at.button[0].click().run()
    assert not at.exception
    # Flag three contracts and give a reason for each.
    for i in range(config.REVIEW_BUDGET):
        flags = [c for c in at.checkbox if c.label.endswith("Flag for closer review")]
        flags[i].check().run()
    for ta in at.text_area:
        ta.input("High ground risk at outline design").run()
    submit = [b for b in at.button if b.label == "Submit my choices"][0]
    submit.click().run()
    assert not at.exception
    assert any("saved" in s.value for s in at.success)
    import pandas as pd
    log = pd.read_csv(config.DECISIONS_LOG_CSV)
    assert log.loc[0, "participant_id"] == "P99"
    assert len(log.loc[0, "flagged_labels"].split(";")) == config.REVIEW_BUDGET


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
