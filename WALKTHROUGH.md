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

1. **Start:** participant ID (no names) and a consent tick box.
2. **Threshold slider:** for the chosen threshold, a small table recalculates the overruns caught,
   missed and false alerts on all 136 historical test contracts, for both approaches. This lets
   participants see the trade-off (TAM: perceived usefulness).
3. **Contract cards:** each card shows both risks as bars, with "⚠️ alert" next to any approach
   that would alert at the current threshold. Further award-stage details sit in a fold-out
   "Contract details" section. The real outcome is **hidden**, so participants judge as they
   would at award.
4. **Decision:** a "Flag for closer review" tick box on each card. Once 3 are ticked the others
   are disabled (a limited review budget), and each flagged card asks for a reason.
5. **Log:** one row per participant in `logs/participant_decisions.csv`: time, ID, seconds on task,
   final threshold, every threshold tried, flagged contracts and reasons. You can then compare
   their choices with what they say in interview (RQ3).
6. **Researcher view:** reached by adding `?view=researcher` to the address, so participants never
   see a link to it. It is password-protected, shows the RQ1/RQ2 table and has download buttons.
   The password is kept in Streamlit secrets or an environment variable, never in the code.

No participant data goes into the model. The model is fixed before testing starts.

## 11. Limitations to acknowledge

- Synthetic data until real records are obtained.
- The benchmark is deliberately simple. Another reasonable benchmark (e.g. overall rate, or a
  logistic regression) could be added as a sensitivity check.
- The decision log on Streamlit Community Cloud is temporary, so download it after each session.
- Random forest probabilities are not formally calibrated.

## AI acknowledgement

Claude (Anthropic) helped write this code. Say so in Section 17 of your proposal and in your
dissertation, following the university's AI-use policy, and make sure you can explain every part
of it yourself.
