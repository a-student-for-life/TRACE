# TRACE: Trajectories Reviewed Against Court Evidence

Do ships convicted of deliberately discharging oily waste ("magic pipe" cases under the U.S. Act
to Prevent Pollution from Ships) behave differently on AIS from matched ships of the same type
and size on the same trade? TRACE compares every such ship convicted in U.S. courts for
detections from 2015 to 2025 with 10 matched control ships. It uses Global Fishing Watch AIS-off,
loitering and port-visit events worldwide, plus the WAKE detectors on Marine Cadastre tracks in
U.S. waters.

Janice Miranda, Department of Computer Engineering, Don Bosco Institute of Technology, Mumbai.
Follow-up to [WAKE](https://github.com/a-student-for-life/WAKE).

## Status

| Stage | State |
| --- | --- |
| 0. Pilot | Done 15 Nov 2026: conditional go (`pilot/PILOT_REPORT.md`) |
| A. Case table from court records | Done: `data/cases.csv` (56 ships, bulletin sources) |
| First-look plan | `FIRST_LOOK_PLAN.md`, committed before outcomes were pulled |
| Matched comparison | Done: `pilot/FIRST_LOOK_RESULTS.md` |
| Manuscript | `paper/` (build: pdflatex, bibtex, pdflatex, pdflatex; figures from `paper/make_paper_assets.py`) |

## Global Fishing Watch API use

`trace/gfw.py` is the only way the code reaches the GFW API. It keeps the project far below
GFW's limits (50,000 requests a day, 1,500,000 a month):

- its own caps of 10,000 a day and 150,000 a month, counted in a ledger that survives restarts;
- it stops if GFW's own counters show fewer than 10,000 daily or 100,000 monthly requests left;
- at least 0.5 s between requests;
- every response is cached on disk, so reruns cost nothing;
- a `429` stops the run at once; server errors are retried at most 4 times with backoff.

The token is read from `GFW_TOKEN` or `~/.trace_secrets/gfw_token`. It is never stored in this
repository.

**Attribution.** Powered by [Global Fishing Watch](https://globalfishingwatch.org). Data from
Global Fishing Watch APIs, datasets `public-global-vessel-identity`,
`public-global-port-visits-events`, `public-global-gaps-events` and
`public-global-loitering-events` (latest versions), accessed November 2026 at
https://globalfishingwatch.org/our-apis/. GFW data are used for non-commercial research
under CC BY-NC 4.0, and files derived from them in this repository carry the same terms.

## Running

```
python3 -I pilot/gfw_pilot.py      # Stage 0 pilot
```
