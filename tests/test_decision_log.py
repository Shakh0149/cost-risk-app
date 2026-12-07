"""The permanent decision log must never lose a submission."""
import base64
import io

import pandas as pd

import config
import decision_log


class FakeGitHub:
    """Pretends to be the GitHub contents API, including one write clash."""
    def __init__(self, clash_once=False):
        self.text, self.sha, self.clash_once, self.puts = None, None, clash_once, 0

    def get(self, url, headers, timeout):
        return _Resp(404) if self.text is None else _Resp(200, {
            "content": base64.b64encode(self.text.encode()).decode(), "sha": self.sha})

    def put(self, url, headers, json, timeout):
        self.puts += 1
        if self.clash_once:
            self.clash_once = False
            return _Resp(409)
        assert json.get("sha") == self.sha
        self.text = base64.b64decode(json["content"]).decode()
        self.sha = f"v{self.puts}"
        return _Resp(201)


class _Resp:
    def __init__(self, code, body=None):
        self.status_code, self._body = code, body

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def _setup(monkeypatch, tmp_path, fake):
    monkeypatch.setattr(config, "DECISIONS_LOG_CSV", str(tmp_path / "logs" / "d.csv"))
    monkeypatch.setenv("LOG_GITHUB_TOKEN", "x")
    monkeypatch.setenv("LOG_GITHUB_REPO", "me/logs")
    monkeypatch.setattr(decision_log, "_secret", lambda n: {"LOG_GITHUB_TOKEN": "x",
                                                             "LOG_GITHUB_REPO": "me/logs"}[n])
    monkeypatch.setattr(decision_log.requests, "get", fake.get)
    monkeypatch.setattr(decision_log.requests, "put", fake.put)
    monkeypatch.setattr(decision_log.time, "sleep", lambda s: None)


def test_saves_locally_and_online(monkeypatch, tmp_path):
    fake = FakeGitHub()
    _setup(monkeypatch, tmp_path, fake)
    assert decision_log.save_decision({"participant_id": "P01", "x": 1}) == []
    assert decision_log.save_decision({"participant_id": "P02", "x": 2}) == []
    online = pd.read_csv(io.StringIO(fake.text))
    assert online["participant_id"].tolist() == ["P01", "P02"]
    assert len(pd.read_csv(config.DECISIONS_LOG_CSV)) == 2
    assert decision_log.load_log()["participant_id"].tolist() == ["P01", "P02"]


def test_retries_after_a_write_clash(monkeypatch, tmp_path):
    fake = FakeGitHub(clash_once=True)
    _setup(monkeypatch, tmp_path, fake)
    assert decision_log.save_decision({"participant_id": "P03"}) == []
    assert "P03" in fake.text


def test_network_failure_keeps_local_copy(monkeypatch, tmp_path):
    fake = FakeGitHub()
    _setup(monkeypatch, tmp_path, fake)

    def boom(*a, **k):
        raise ConnectionError("offline")
    monkeypatch.setattr(decision_log.requests, "get", boom)
    warnings = decision_log.save_decision({"participant_id": "P04"})
    assert warnings and "local copy was saved" in warnings[0]
    assert pd.read_csv(config.DECISIONS_LOG_CSV)["participant_id"].tolist() == ["P04"]
