# Code walkthrough (for your write-up and viva)

This explains what each part of the code does and **why**, in the order the work happens. Read it
alongside the code: every section of the code has comments that match these headings.

## 1. Settings live in one place (`config.py`)

All the decisions from Section 3 of your proposal are variables here: the overrun threshold
(10%), the split year (2021), the benchmark grouping (scheme type + value band) and the matched
false-alert rate (20%). These are **placeholders**. When you and your supervisor agree the final
values, change them here and re-run `model.py`; nothing else needs editing.

*Viva point:* keeping settings separate makes the analysis reproducible and transparent. An
examiner can see every assumption in one file.

## 2. Synthetic data (`make_sample_data.py`)

Real contract access is unverified, so this script makes 420 fake contracts between 2012 and 2024.
Each has fields a project team would know **at award** (scheme type, region, budget, value band,
procurement route, design stage, ground risk, utilities diversions, planned duration) plus a final
cost, which is only known after completion.

Overruns are generated from a hidden rule the models never see. Part of the rule depends on scheme
type (which the benchmark can learn), and part depends on **combinations** of factors, for example
outline design together with high ground risk (which only a flexible model can learn).

*Viva point:* say plainly that results on synthetic data only show the pipeline works. They are not
evidence about National Highways contracts. The fixed `RANDOM_SEED` means the same data is made
every time.

## 3. The target (`model.py`, `load_contracts`)

`cost_growth = final cost / award budget − 1`. A contract is labelled an **overrun (1)** if cost
growth is above the threshold, otherwise **0**. Final cost is used only for this label.

## 4. Avoiding data leakage (`CATEGORICAL`, `NUMERIC`)

Only award-stage fields are given to the models. Anything known after award (variation orders,
final cost, actual duration) would let the model "see the answer", giving accuracy that could never
be achieved in practice (Hamdan et al., 2025; Coffie et al., 2023).

## 5. Temporal split (`temporal_split`)

Contracts awarded before 2021 are **training** data, those from 2021 onwards are **test** data. A
random split would mix past and future, which flatters the model. A time-based split copies how the
tool would really be used: built on past contracts and applied to new ones. On the sample data this
gives 284 training and 136 test contracts.

## 6. Historical benchmark (`fit_benchmark`, `predict_benchmark`)

The benchmark's risk for a contract is **the overrun rate among training contracts with the same
scheme type and value band**. It is a simple "reference class" approach that a cost team could do
in a spreadsheet.

Small groups are **smoothed**: we add 5 imaginary contracts at the overall overrun rate. Without
this, a group with only 2 contracts, both on budget, would get a 0% risk, which is not believable.
A group that never appears in training gets the overall rate.

## 7. Random forest (`fit_random_forest`)

- **One-hot encoding** turns each category (e.g. "Smart motorway") into its own 0/1 column, because
  the algorithm needs numbers.
- A **random forest** is many decision trees (500 here), each trained on a random sample of
  contracts and fields. The risk is the share of trees that predict "overrun". Averaging many
  trees makes it more stable than one tree, and trees can capture combinations such as
  "outline design **and** high ground risk".
- **Tuning:** `GridSearchCV` tries 24 combinations of tree depth, minimum leaf size and number of
  fields per split, using 5-fold cross-validation **inside the training period only**, and keeps the
  combination with the best AUC. The test contracts are never used for tuning.
- No class re-weighting is used, so the output reads as a probability on the same 0 to 100% scale
  as the benchmark. That matters because participants see the two numbers side by side.

## 8. Evaluation (`main`, `confusion_at`, `threshold_for_far`)

**RQ1, overall ranking ability:** **AUC** is the chance that a randomly chosen overrun gets a higher
risk than a randomly chosen on-budget contract (0.5 = guessing, 1 = perfect). **Average precision**
summarises the precision-recall curve, which is useful when overruns are the minority class.

**RQ2, a fair head-to-head:** an approach can catch more overruns simply by alerting more
contracts. To compare fairly, each approach gets its own threshold, set so that it wrongly flags
**no more than 20% of on-budget contracts** (the matched false-alert rate). Then we count overruns
**caught**, **missed** and **false alerts**. The benchmark gives the same score to every contract in
a group, so it cannot always hit exactly 20%; the actual rate is reported (18% on the sample data).

Sample-data results (synthetic, for illustration only):

| | AUC | Caught | Missed | False alerts |
|---|---|---|---|---|
| Historical benchmark | 0.61 | 14 | 32 | 16 |
| Random forest | 0.63 | 19 | 27 | 18 |

With real data, report these alongside confidence intervals or a significance test if your
supervisor asks for one. With only around 136 test contracts the difference may not be significant.

## 9. Choosing the example contracts (`pick_app_contracts`)

Ten test contracts are shown in the app. Five are where the two approaches **disagree most** (the
decisions most worth discussing in interviews) and five are random. They are relabelled "Contract A"
to "Contract J" so no real names or IDs are shown to participants (Section 11 [CHECK]).

## 10. The app (`app.py`)

Streamlit turns a Python script into a web page and re-runs the script on every tap.
`st.session_state` remembers each participant's progress between taps.

**Mobile-first design.** The app is a web app laid out for phones: `layout="centered"` gives one
narrow column, and each contract is a card rather than a wide table, so nothing needs sideways
scrolling. Participants open a link; there is nothing to install, which keeps the barrier low for
busy professionals (TAM: perceived ease of use). It is not a native iOS/Android app: that would
need app-store or test-build distribution for 30 people and would not change what is being tested.

1. **Start:** a one-page ethics and consent screen (two consent tick boxes, nothing saved), then the participant ID (no names).
2. **Threshold slider:** for the chosen threshold, a small table recalculates the overruns caught,
   missed and false alerts on all 136 historical test contracts, for both approaches. This lets
   participants see the trade-off (TAM: perceived usefulness).
3. **Contract cards:** each card shows both risks as bars, with "⚠️ alert" next to any approach
   that would alert at the current threshold. Further award-stage details sit in a fold-out
   "Contract details" section. The real outcome is **hidden**, so participants judge as they
   would at award.
4. **Decision:** a "Flag for closer review" tick box on each card. Once 3 are ticked the others
   are disabled (a limited review budget), and each flagged card asks for a reason.
5. **Log:** one row per participant, saved by `decision_log.py` (see section 15): time, ID, seconds on task,
   final threshold, every threshold tried, flagged contracts and reasons. You can then compare
   their choices with what they say in interview (RQ3).
6. **Researcher view:** reached by adding `?view=researcher` to the address, so participants never
   see a link to it. It is password-protected, shows the RQ1/RQ2 table and has download buttons.
   The password is kept in Streamlit secrets or an environment variable, never in the code.

No participant data goes into the model. The model is fixed before testing starts.

## 11. Data readiness check (`check_data.py`)

Run this the moment a real data file arrives. It answers the week 2 go/no-go question from the
poster without you having to open the file:

- **Columns:** are the fields the model needs present and readable?
- **Leakage:** any extra column whose name suggests it was known only after award (final,
  actual, outturn, variation, claim, delay...) is flagged so it is never used as an input.
- **Usable rows:** rows with no award date, no award budget or no final cost (unfinished
  contracts) are counted and dropped; duplicates and extreme cost growth (possible £ vs £m
  errors) are flagged.
- **Counts:** contracts and overruns overall and either side of the split year.
- **Decision:** **Plan A** with at least 150 contracts and 40 overruns (full test), **Plan B**
  if fewer (exploratory, wide uncertainty), **Plan C** if no usable overrun data (revise scope
  with your supervisor). The limits are in `config.py`.

*Viva point:* the go/no-go rule was set **before** seeing the data, which protects against
choosing the analysis to suit the results.

## 12. How sure are we? (`bootstrap_auc`, `mcnemar_caught`, `calibration_table`)

A single AUC on about 136 contracts could easily change with a different sample, so three
checks are added:

- **Bootstrap 95% confidence intervals (RQ1).** The test contracts are re-drawn with
  replacement 2,000 times and the AUCs recomputed each time. The middle 95% of results is
  the interval. Overruns and on-budget contracts are re-drawn separately so each resample has
  both. The key number is the interval for the **difference** (forest minus benchmark): if it
  includes 0, the data cannot say which is better.
- **Exact McNemar test (RQ2).** At the matched false-alert rate, only the overruns that **one**
  approach caught and the other missed tell us anything. If both approaches were equally good,
  each of those would be a coin flip, so a binomial test gives the p-value.
- **Calibration.** Participants see risks as percentages, so "30%" should mean roughly 3 in 10
  such contracts overrun. The **Brier score** (average squared gap between predicted risk and
  what happened, lower is better) and a table of predicted vs actual rates check this.

Sample-data results (synthetic): AUC difference +0.017, 95% CI
-0.051 to +0.088; 7 overruns caught only by
the forest, 2 only by the benchmark, McNemar p = 0.18. So on this data the forest's lead is
**not** statistically significant.

*Viva point:* report this honestly. "No significant difference" is a valid answer to RQ1 and
RQ2, and the qualitative strand (RQ3) still tells you whether professionals find the tool useful.

## 13. Sensitivity checks (`sensitivity.py`)

Re-runs the full comparison changing **one** setting at a time: overrun at 5% and 20%, split
year one earlier and one later, benchmark grouped by scheme type only, and a 10% matched
false-alert rate. It also adds a **logistic regression**, a simpler statistical model, as a
third approach. Results go to `outputs/sensitivity.csv`; the main results are not changed.

On the sample data the forest's lead is not stable (it trails the benchmark at a 5% overrun
definition), and logistic regression matches or beats it in most scenarios.

*Viva point:* if the conclusion flips under reasonable alternative choices, it is fragile and
should be stated cautiously. If logistic regression does as well as the forest, the forest's
extra complexity is not justified on this data.

## 14. Explainability (`feature_importance`)

**Permutation importance:** shuffle one award-stage field at a time on the test contracts and
measure how much the forest's AUC drops. A large drop means the forest relies on that field.
Whole fields are shuffled, not individual one-hot columns, so the answer is per field (e.g.
"design stage at award"). Shown as a bar chart in the researcher view and saved to
`outputs/feature_importance.csv`. It is shown to you, not to participants, so the task they
complete stays as described in the proposal.

*Viva point:* this links to the explainability literature in your plan (Chen 2025; Alazawy 2025)
and helps you discuss **why** the forest disagrees with the benchmark on particular contracts.
Note it shows what the model uses, not what causes overruns.

## 15. A permanent decision log (`decision_log.py`)

Streamlit Community Cloud deletes files on restart, so each submission is saved twice: to the
local CSV and, if set up, as a new commit to a CSV in a **private** GitHub repository (setup in
README.md). If two people submit at the same moment GitHub rejects one write; the code re-reads
the file and tries again so nothing is lost. If the online save fails, the local copy is still
written and the participant is asked to tell you.

*Viva point:* only participant IDs and task choices are stored, never names, matching your ethics
statement. The token can only reach that one repository.

## 16. Automated tests (`tests/`, run `pytest`)

19 tests check, among other things, that no outcome field is a model input, that the
training contracts all come before the test contracts, that the matched threshold never
exceeds the false-alert rate, that the decision log survives a write clash and a network
failure, and that a participant can complete the whole task in the real app.

## 16a. Dummy participants and the decision analysis

`make_dummy_participants.py` invents 30 participants with four decision styles (follows the
forest, follows the benchmark, own judgement, mixed) and 6 short interview transcripts. They are
**synthetic, for testing and practice only**. `analyse_decisions.py` then works out, for each
participant, how many of their three flags matched the forest's top 3 and the benchmark's top 3.
With real participants, compare that with what they say in interview (RQ3): someone who says they
"don't trust the model" but flagged its top 3 is an interesting case to discuss.

*Viva point:* you tested the analysis on dummy data before collecting real data, so the analysis
was fixed in advance. Say clearly that no dummy data appears in your results.

## 17. Limitations to acknowledge

- Synthetic data until real records are obtained.
- The benchmark is deliberately simple; section 13 checks a simpler grouping and a logistic
  regression.
- The local decision log on Streamlit Community Cloud is temporary; set up the permanent copy
  (section 15) before testing.
- Random forest probabilities are checked for calibration (section 12) but not re-calibrated.
- Small test sets give wide confidence intervals; a non-significant result is likely.

## AI acknowledgement

Claude (Anthropic) helped write this code. Say so in Section 17 of your proposal and in your
dissertation, following the university's AI-use policy, and make sure you can explain every part
of it yourself.
