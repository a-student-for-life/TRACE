# TRACE power simulation (15 Nov 2026)

Script: `pilot/power_sim.py`. Data: `pilot/out/power_sim_ships.csv`, `pilot/out/power_sim_results.json`.
No convicted ship's outcomes were used.

## Base rate of AIS-off among ordinary ships

A random sample of 130 foreign-flag cargo-class ships was drawn (the tanker class returned no ships from the server-side filter): 5 per quarter, each with a
confidence-4 port visit in the US EEZ, Q1 2018 to Q2 2024. 115 had AIS in both the year before
and the year after their US arrival.

- **92% had zero GFW intentional AIS-off events in the whole year before arrival.**
- The mean was 0.12 events in the year before and 0.09 in the year after.
- The ranks in the two years were correlated (Spearman 0.68): the few ships that go dark tend to
  keep doing it.

## Power with 26 cases (24 with a post year) and 10 controls each, alpha 0.05

Effect = how many times more often a convicted ship goes dark during its offence year (rate ratio).

| Rate ratio | Cross-sectional design | Before/after design | Mean AUC, cross-sectional |
| --- | --- | --- | --- |
| 1 (no effect) | 5% | 5% | 0.50 |
| 1.5 | 13% | 10% | 0.52 |
| 2 | 24% | 14% | 0.53 |
| 3 | 54% | 31% | 0.56 |
| 5 | 88% | 70% | 0.61 |

## Reading

- AIS-off is so rare among these ships that 26 convicted ships can only reveal a very large
  difference: about 5 times the normal rate for 80% or more power.
- **The before/after design is worse, not better.** With 92% zeros there is almost no
  within-ship variation for it to exploit. The earlier suggestion that it would add power was
  wrong.
- The rarity is itself a finding: about 8 in 100 ordinary ships calling at US ports log an
  intentional AIS-off event in a year. Any "dark vessel" flag therefore starts from a low base
  rate.
