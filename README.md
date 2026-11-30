# TRACE: Trajectories Reviewed Against Court Evidence

Code, analysis rules and results for the paper:

> Miranda, J. TRACE: Do Ships Convicted of Illegal Oil Discharge Switch Off AIS? Matched and
> Within-Ship Tests Using U.S. Court Cases. Manuscript, 2026.

Case set on Zenodo: [10.5281/zenodo.24678730](https://doi.org/10.5281/zenodo.24678730)

Janice Miranda, Department of Computer Engineering, Don Bosco Institute of Technology, Mumbai.

## The study in brief

Maritime risk tools treat gaps in a ship's AIS track as a warning sign of illegal oil discharge.
TRACE tests this against ships proven in court to have discharged. It compiles 51 commercial ships
convicted in U.S. federal courts of oil or oily-waste offences under the Act to Prevent Pollution
from Ships (detected 2012 to 2025), fixes each ship's arrival date and discharge period from the
court record, and asks two questions with Global Fishing Watch (GFW) data:

1. Did the 21 measurable convicted ships go dark (intentional AIS-off events) more often in the 180
   days before they were caught than 210 matched ordinary ships?
2. Within 16 convicted ships, were AIS-off events more frequent during the stated discharge period?

Main results: 3 of 21 convicted ships against 19 of 210 controls (conditional odds ratio 1.7, exact
95% CI 0.29–6.5); within ships, rate ratio 1.0 (exact 95% CI 0.16–5.3). No case came to light
through AIS. The study is exploratory; see the paper's limitations.

## Order of work

Each analysis rule was committed before the outcomes it governs were pulled. Commit times are set
by the author's machine and are not independently timestamped, so they show the order of work
rather than prove it. Every departure from plan is in `DEVIATIONS.md`.

| Rule file | Governs |
| --- | --- |
| `FIRST_LOOK_PLAN.md` | Matched comparison and the reading rule |
| `ANCHOR_AUDIT_RULE.md` | Fixing arrival dates from the court record |
| `OFFENCE_PERIOD_RULE.md` | Within-ship discharge-period test |
| `ROBUSTNESS_RULE.md` | 90-day window and extended offence test |
| `REVIEW_ANALYSIS_RULE.md` | Exact tests, leave-one-out, balance, control redraws |
| `COAST_SENSITIVITY_RULE.md` | Same-coast sensitivity check |

## Repository layout

| Path | Contents |
| --- | --- |
| `dataset/` | The released case set (same files as on Zenodo), with its own README |
| `data/cases.csv` | Working copy of the case table used by the scripts (identical to `dataset/trace_cases.csv`) |
| `trace/gfw.py` | The only code that calls the GFW API, with rate limits and an on-disk cache |
| `pilot/` | All analysis scripts (the folder name dates from the pilot stage) |
| `pilot/out/` | Every result file and matched set used in the paper |
| `pilot/*.md` | Pilot report, power simulation, first-look results, the 10-case manual check |
| `paper/` | LaTeX source of the manuscript and supplement, figures and figure scripts |

## Where each result comes from

| Paper result | Script | Output |
| --- | --- | --- |
| Case identification in AIS records | `pilot/identity_all.py` | `pilot/out/identity_all.csv` |
| Power simulation | `pilot/power_sim.py` | `pilot/out/power_sim_results.json` |
| First matched comparison (earlier versions) | `pilot/first_look.py` | `pilot/out/first_look_*.json` |
| Arrival-date audit and main matched sets | `pilot/audit_rerun.py` | `pilot/out/audit_sets.csv`, `audit_results.json` |
| Offence-period test | `pilot/offence_period.py` | `pilot/out/offence_period_*.csv/json` |
| 90-day window, extended offence test | `pilot/robustness.py` | `pilot/out/robustness_results.json` |
| Balance table and control redraws | `pilot/review_redraws.py` | `pilot/out/review_balance.csv`, `review_redraw_sets.csv` |
| Exact intervals, leave-one-out, flag intervals, redraw estimates | `pilot/review_exact.py` | `pilot/out/review_exact_results.json` |
| Same-coast sensitivity check | `pilot/coast_sensitivity.py` | `pilot/out/coast_sensitivity_results.json` |
| Figures 1–4 | `paper/make_paper_assets.py <out folder>` | `paper/figures/` |
| Figure 5 | `paper/fig5_offence.py` | `paper/figures/fig5_offence.pdf` |

## Reproducing

Python 3.11 or later: `pip install -r requirements.txt`.

**Without a GFW account.** The statistics can be recomputed from the committed result files, with
no API access:

```
python3 -I pilot/review_exact.py
python3 -I pilot/coast_sensitivity.py
python3 -I paper/fig5_offence.py
```

**With a GFW account.** The scripts that pull data (`identity_all`, `first_look`, `audit_rerun`,
`offence_period`, `robustness`, `review_redraws`) and `make_paper_assets.py` need a free GFW API
token in `GFW_TOKEN` or `~/.trace_secrets/gfw_token`. The token is never stored here. Figure 2 also
needs Natural Earth 1:50m land polygons (see the script's docstring).

## Global Fishing Watch API use

`trace/gfw.py` keeps the project far below GFW's limits: its own caps of 10,000 requests a day and
150,000 a month, at least 0.5 s between requests, every response cached on disk, a stop on any
`429`, and at most 4 retries with backoff for server errors and dropped connections.

**Attribution.** Powered by [Global Fishing Watch](https://globalfishingwatch.org). Data from Global
Fishing Watch APIs, datasets `public-global-vessel-identity`, `public-global-port-visits-events`,
`public-global-gaps-events` and `public-global-loitering-events`, accessed November 2026 at
https://globalfishingwatch.org/our-apis/.

## Licence

Code: MIT (see `LICENSE`). Files derived from GFW data, including the outputs in `pilot/out/` and
the arrival dates in `dataset/`, are shared under CC BY-NC 4.0, as GFW's terms require.

## Use of AI

A generative AI tool wrote the analysis code and assisted with drafting the manuscript, as stated
in the paper. The author directed the study, checked cases against the court record and is
responsible for the content.
