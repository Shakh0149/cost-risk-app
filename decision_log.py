"""
decision_log.py - saving participants' decisions so they are never lost.

Streamlit Community Cloud wipes files when the app restarts or sleeps, so a
local CSV alone is not safe for 30 participants. Each submission is therefore
saved in two places:

  1. the local CSV (logs/participant_decisions.csv), as before, and
  2. if set up, a PRIVATE GitHub repository that only you can see. Every
     submission becomes a new commit to a CSV file there, so it survives
     restarts and you also get a history of every change.

To switch on (2), add these to the app's Streamlit secrets (see README.md):
    LOG_GITHUB_TOKEN = "github_pat_..."   # fine-grained token, Contents: read and write
    LOG_GITHUB_REPO  = "your-name/cost-risk-logs"   # a PRIVATE repository
Without them, only the local CSV is used (fine on your own laptop).
"""
import base64
import io
import os
import time

import pandas as pd
import requests

import config

LOG_PATH_IN_REPO = "participant_decisions.csv"
API = "https://api.github.com/repos/{repo}/contents/{path}"


def _secret(name):
    """Read a setting from Streamlit secrets, or an environment variable."""
    try:
        import streamlit as st
        return st.secrets[name]
    except Exception:
        return os.environ.get(name)


def remote_enabled():
    return bool(_secret("LOG_GITHUB_TOKEN") and _secret("LOG_GITHUB_REPO"))


def _headers():
    return {"Authorization": f"Bearer {_secret('LOG_GITHUB_TOKEN')}",
            "Accept": "application/vnd.github+json"}


def _url():
    return API.format(repo=_secret("LOG_GITHUB_REPO"), path=LOG_PATH_IN_REPO)


def _read_remote():
    """Return (log as a DataFrame or None, file version id or None)."""
    r = requests.get(_url(), headers=_headers(), timeout=15)
    if r.status_code == 404:
        return None, None            # no submissions saved yet
    r.raise_for_status()
    body = r.json()
    text = base64.b64decode(body["content"]).decode("utf-8")
    return pd.read_csv(io.StringIO(text), dtype=str), body["sha"]


def _save_remote(row, attempts=4):
    """Add one row to the CSV in the private repository. If two participants
    submit at the same moment, GitHub rejects the second write (409/422); we
    then re-read the file and try again so neither submission is lost."""
    for i in range(attempts):
        log, sha = _read_remote()
        new = pd.DataFrame([row]).astype(str)
        log = new if log is None else pd.concat([log, new], ignore_index=True)
        payload = {"message": f"Decision from {row.get('participant_id', '?')}",
                   "content": base64.b64encode(log.to_csv(index=False).encode()).decode()}
        if sha:
            payload["sha"] = sha
        r = requests.put(_url(), headers=_headers(), json=payload, timeout=15)
        if r.status_code in (200, 201):
            return
        if r.status_code in (409, 422) and i < attempts - 1:
            time.sleep(1 + i)
            continue
        r.raise_for_status()


def save_decision(row):
    """Save one participant's decision. Returns a list of warnings (empty when
    everything worked) so the app can tell the researcher if a copy failed."""
    warnings = []
    os.makedirs(os.path.dirname(config.DECISIONS_LOG_CSV), exist_ok=True)
    new_file = not os.path.exists(config.DECISIONS_LOG_CSV)
    pd.DataFrame([row]).to_csv(config.DECISIONS_LOG_CSV, mode="a",
                               header=new_file, index=False)
    if remote_enabled():
        try:
            _save_remote(row)
        except Exception as e:  # never lose the local copy because of a network error
            warnings.append(f"Online copy failed ({type(e).__name__}). The local copy was saved.")
    return warnings


def load_log():
    """All decisions so far: from the private repository if set up (the
    permanent copy), otherwise the local CSV. Returns None if there are none."""
    if remote_enabled():
        try:
            log, _ = _read_remote()
            return log
        except Exception:
            pass
    if os.path.exists(config.DECISIONS_LOG_CSV):
        return pd.read_csv(config.DECISIONS_LOG_CSV)
    return None
