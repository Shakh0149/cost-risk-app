# Data check: `data/contracts_sample.csv`

Rows in file: **420**

## Summary
- Usable contracts: **420**
- Overruns (final cost more than 10% above award budget): **122** (29% of usable)
- Award dates: 2012-02-13 to 2024-06-21
- Training (awarded before 2021): 284 contracts, 76 overruns
- Test (awarded 2021 or later): 136 contracts, 46 overruns
- Median cost growth: +4.5%

## Decision
**Plan A**: enough contracts and overruns for the full random forest vs benchmark test.

_Note: config.py says this is synthetic data._
