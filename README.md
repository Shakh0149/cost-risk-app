# Cost-risk review app

Dissertation artefact for *Predicting cost overruns at contract award on National Highways
road improvement projects in England: random forest versus a historical benchmark*.

> **All data in this folder is synthetic (made up).** Access to real contract records is not
> yet confirmed. The scripts run unchanged on a real CSV with the same columns.

## Files

| File | What it does |
|---|---|
| `config.py` | Every research setting (overrun threshold, split year, false-alert rate, number of contracts shown). Change settings here only. |
| `make_sample_data.py` | Creates 420 synthetic contracts in `data/contracts_sample.csv`. |
| `model.py` | Builds the benchmark and random forest, evaluates them on later contracts (RQ1, RQ2), and writes the files the app needs to `outputs/`. |
| `app.py` | The Streamlit app participants use (phone-first layout), plus a password-protected researcher view. |
| `.streamlit/config.toml` | Hides Streamlit's developer menu from participants and sets the colour. |
| `requirements.txt` | The Python packages needed. |
| `WALKTHROUGH.md` | Plain-English explanation of the code, for your write-up and viva. |

## Run it on your laptop

1. Install Python 3.10 or newer from python.org.
2. Open a terminal in this folder and run:
   ```
   pip install -r requirements.txt
   python make_sample_data.py      # only while using synthetic data
   python model.py                 # takes about a minute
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

The app is laid out for phones first: one column, one card per contract, tick boxes to flag.
Participants just open the link in their phone browser. Nothing needs installing. To make it feel
like an app, they can add it to their home screen (iPhone: Safari > Share > **Add to Home
Screen**; Android: Chrome > menu > **Add to Home screen**). It also works on a laptop.
See `phone_screenshots.png`.

**Important:** Streamlit Community Cloud does not keep files permanently. The decision log is
wiped when the app restarts or goes to sleep. **Download the log from the researcher view
after every session.** (If this becomes a problem, the log can be switched to a Google Sheet.)

**Never upload real or confidential contract data to a public repository.** For real data, run
the app on your own laptop during sessions, or check your university's data rules first.

## Using real data later

1. Save your contracts as a CSV with these columns: `contract_id, award_date (YYYY-MM-DD),
   scheme_type, region, award_budget_gbp_m, value_band, procurement_route,
   design_stage_at_award, ground_risk_rating, utilities_diversions (True/False),
   planned_duration_months, final_cost_gbp_m`. If your data has different award-stage fields,
   change `CATEGORICAL` and `NUMERIC` at the top of `model.py` and the table in `app.py`.
2. In `config.py`, set `CONTRACTS_CSV` to the file and `USING_SYNTHETIC_DATA = False`.
3. Run `python model.py` again, then the app.
