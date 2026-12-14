# Cost-risk review app

Dissertation artefact for *Predicting cost overruns at contract award on National Highways
road improvement projects in England: random forest versus a historical benchmark*.

> **All data in this folder is synthetic (made up).** Access to real contract records is not
> yet confirmed. The scripts run unchanged on a real CSV with the same columns.

## Files

| File | What it does |
|---|---|
| `config.py` | Every research setting (overrun threshold, split year, false-alert rate, go/no-go limits, number of contracts shown). Change settings here only. |
| `check_data.py` | **Run first on any real data.** Checks columns, flags fields that leak the outcome, counts contracts and overruns, and says which week 2 plan applies (A, B or C). Report saved to `outputs/data_check.md`. |
| `make_sample_data.py` | Creates 420 synthetic contracts in `data/contracts_sample.csv`. |
| `model.py` | Builds the benchmark and random forest, evaluates them on later contracts (RQ1, RQ2) with confidence intervals, a McNemar test, calibration and feature importance, and writes the files the app needs to `outputs/`. |
| `sensitivity.py` | Re-runs the comparison under other reasonable settings (5% and 20% overrun, other split years, simpler benchmark, 10% false-alert rate) and adds a logistic regression. Writes `outputs/sensitivity.csv`. |
| `analyse_decisions.py` | Summarises the participant log for RQ3: whose top-3 contracts people followed (forest or benchmark), threshold use, time on task, and common words in reasons. |
| `make_dummy_participants.py` | **SYNTHETIC test data only.** Makes 30 dummy participants (`DUMMY-01` to `DUMMY-30`) in the app's log format and 6 dummy interview transcripts, in `data/dummy/`. |
| `app.py` | The Streamlit app participants use (phone-first layout), plus a password-protected researcher view. |
| `ui.py` | The **Roadsight** app look: logo, dark theme, splash screen, top bar, bottom tab bar, animated risk gauges, contract cards and dashboard charts. Blue = historical benchmark, orange = random forest, aqua = logistic regression; green / red / amber = caught / missed / false alert, always with an icon and a word so colour is never the only cue. |
| `decision_log.py` | Saves each participant's decisions locally and, if set up, permanently to a private GitHub repository. |
| `tests/` | Automated checks (run `pytest`): no data leakage, correct split, benchmark, matched threshold, statistics, decision log and a full run-through of the app. |
| `.streamlit/config.toml` | Hides Streamlit's developer menu from participants and sets the colour. |
| `requirements.txt` | The Python packages needed. |
| `WALKTHROUGH.md` | Plain-English explanation of the code, for your write-up and viva. |

## Run it on your laptop

1. Install Python 3.10 or newer from python.org.
2. Open a terminal in this folder and run:
   ```
   pip install -r requirements.txt
   python make_sample_data.py      # only while using synthetic data
   python check_data.py            # data readiness check (go/no-go)
   python model.py                 # takes about a minute
   python sensitivity.py           # optional, a few minutes
   pytest                          # optional, checks everything still works
   ```
3. Set a researcher password and start the app:
   - Mac/Linux: `RESEARCHER_PASSWORD=choose-one streamlit run app.py`
   - Windows (PowerShell): `$env:RESEARCHER_PASSWORD="choose-one"; streamlit run app.py`
4. Your browser opens the app. For the researcher view, add `?view=researcher` to the address
   (for example `http://localhost:8501/?view=researcher`).

## Put it online for participants (free)

1. Create a GitHub account and a new repository, and upload everything in this folder
   **except** `logs/` and any real contract data.
2. Go to share.streamlit.io, sign in with GitHub, choose **Create app**, pick the
   repository and set the main file to `app.py`.
3. In the app's **Settings > Secrets**, add: `RESEARCHER_PASSWORD = "choose-one"`
4. Send participants the app link and their participant ID. For yourself, the researcher view is
   the same link with `?view=researcher` on the end.

## On phones

Participants first see a **research ethics and consent screen** (`consent.py`): the university
logo, a short welcome, a privacy and professional disclaimer, expandable copies of the
Participant Information Sheet and Consent Form (with PDF downloads, from `assets/ethics/`), two
consent tick boxes and **I Consent — Launch Prototype** / **Decline and Exit**. The prototype
cannot be reached until both boxes are ticked. Nothing on that screen is saved. After Submit,
a debrief screen thanks them and offers **End session and clear my inputs**; the Profile tab
also lets them stop early without submitting. If the ethics documents change, replace both the
PDF and the matching `.md` file in `assets/ethics/`.

Then they see **Roadsight**, laid out like a phone app: a splash screen, a sign-in screen
(participant ID), then four tabs in a bottom bar: **Home** (progress and the three
steps), **Contracts** (the 10 cards with risk gauges and the flag tick boxes), **Insights** (the
alert threshold and what each engine would have caught) and **Profile** (their ID and the study
information). "Roadsight" is a working name you can change in `ui.py` (`BRAND`).

The app is laid out for phones first: one column, one card per contract, tick boxes to flag.
Participants just open the link in their phone browser. Nothing needs installing. To make it feel
like an app, they can add it to their home screen (iPhone: Safari > Share > **Add to Home
Screen**; Android: Chrome > menu > **Add to Home screen**). It also works on a laptop.
See `phone_screenshots.png`.

## Keep participants' answers permanently (do this before testing)

Streamlit Community Cloud does not keep files: the local decision log is wiped when the app
restarts or goes to sleep. To keep a permanent copy, the app can save every submission to a
**private** GitHub repository that only you can see:

1. On GitHub, create a new **private** repository, e.g. `cost-risk-logs` (leave it empty).
2. Go to GitHub **Settings > Developer settings > Personal access tokens > Fine-grained tokens >
   Generate new token**. Under *Repository access* choose **Only select repositories** and pick
   `cost-risk-logs`. Under *Permissions > Contents* choose **Read and write**. Set an expiry after
   your testing ends. Copy the token.
3. In the Streamlit app's **Settings > Secrets**, add:
   ```
   LOG_GITHUB_TOKEN = "github_pat_..."
   LOG_GITHUB_REPO = "your-github-name/cost-risk-logs"
   ```
4. Open the researcher view: it should say *Permanent copy: private GitHub repository*. Do one
   test submission with a dummy ID (e.g. `TEST`) and check it appears in `cost-risk-logs`.

Each submission becomes a new commit, so you also have a dated history. If the online copy ever
fails, the participant is asked to tell you and the local copy is still saved, so download it
from the researcher view straight away. Delete the token and the repository when your data
retention period ends, as stated in your ethics application.

**Never upload real or confidential contract data to a public repository.** For real data, run
the app on your own laptop during sessions, or check your university's data rules first.

## Dummy participants (testing and practice only)

> **⚠️ The dummy participants and transcripts are made up by a script. They must never appear in
> your dissertation results, appendices, poster or viva as if they were real. Reporting them as
> findings would be research misconduct.**

They let you test everything before real participants exist:

```
python make_dummy_participants.py
python analyse_decisions.py data/dummy/dummy_participant_decisions.csv
```

- In the researcher view, tick **Preview with dummy participants** to see the log screen filled in.
- Use the transcripts in `data/dummy/transcripts/` to practise coding and building themes.
- Every ID starts with `DUMMY-`, every transcript starts and ends with a SYNTHETIC banner, and the
  dummy analysis is saved in `data/dummy/`, never in `outputs/`, so it cannot mix with real data.
- Real participant decisions go to `logs/` (and the private log repository) only.

## Using real data later

1. Run `python check_data.py yourfile.csv` as soon as the data arrives. It tells you whether
   you are in Plan A, B or C and lists anything to fix.
2. Save your contracts as a CSV with these columns: `contract_id, award_date (YYYY-MM-DD),
   scheme_type, region, award_budget_gbp_m, value_band, procurement_route,
   design_stage_at_award, ground_risk_rating, utilities_diversions (True/False),
   planned_duration_months, final_cost_gbp_m`. If your data has different award-stage fields,
   change `CATEGORICAL` and `NUMERIC` at the top of `model.py` and the table in `app.py`.
3. In `config.py`, set `CONTRACTS_CSV` to the file and `USING_SYNTHETIC_DATA = False`.
4. Run `python model.py` and `python sensitivity.py` again, then the app.
