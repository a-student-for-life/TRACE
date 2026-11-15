# TRACE first look: results (15 Nov 2026)

Analysis as fixed in `FIRST_LOOK_PLAN.md` (commit 99c31e2, made before any outcome was pulled).
Script `pilot/first_look.py`; data `pilot/out/first_look_sets.csv`, `pilot/out/first_look_results.json`.
These results are exploratory.

28 convicted ships qualified. Nederland Reefer was dropped under the plan's rule (fewer than 5
controls), leaving **27 matched sets with 270 controls**.

## Primary: intentional AIS-off events, 180 days before detection

| Measure | Convicted ships | Matched controls |
| --- | --- | --- |
| Share with at least one AIS-off event | 4 of 27 (14.8%) | 21 of 270 (7.8%) |
| Mean events per 30 days at sea | 0.080 | 0.036 |

- Rate ratio **2.2** (95% bootstrap CI 0.28 to 5.2)
- AUC **0.54**, within-set permutation p = 0.17 (two-sided)

The convicted ships with AIS-off events were Evridiki (4 events, about 152 hours dark), Ridgebury
Alexandra Z (2 events, 33 hours), Kriti Ruby (1 event, about 345 hours dark) and Good Heart (1
event, 18 hours).

**Reading under the pre-set rule:** the point estimate falls between 1.5 and 3, so the signal is
**possible but unproven**. That points to a short communication or a WAKE section, not a full
standalone paper.

## Secondary (exploratory)

- AIS-off hours as a share of time at sea: rate ratio 2.5 (CI 0.13 to 10.1), AUC 0.54, p = 0.17.
- Loitering: AUC 0.52, p = 0.70, so no difference by rank. The mean-based rate ratio of 0.59
  (CI 0.39 to 0.82) comes from a few high-loitering controls and should not be read as convicted
  ships loitering less.
