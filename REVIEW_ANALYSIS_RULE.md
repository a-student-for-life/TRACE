# Analyses added in response to review (30 November 2026)

Written and committed before the seed redraws below pull any outcome. The exact tests and the
leave-one-out analysis reuse outcomes already reported; they change how the existing data are
summarised, not what data are used.

## 1. Exact conditional inference (replaces the bootstrap interval as the primary interval)

- Matched comparison, event counts: conditional Poisson model stratified by matched set, with
  log(days at sea) as offset. Conditioning on the total events in each set, the convicted ship's
  count is binomial with probability t_c·RR / (t_c·RR + Σ t_k), where t are days at sea. The
  conditional maximum-likelihood rate ratio, an exact 95% interval (inversion of the two one-sided
  exact tests, each at 2.5%) and the exact two-sided p-value (doubling the smaller tail) are reported.
  Sets with no events contribute nothing.
- Matched comparison, any event (binary): exact conditional logistic regression stratified by
  matched set (Fisher's noncentral hypergeometric per set), with the same interval and p-value
  construction. Fisher's exact test on the pooled 2×2 table is reported beside it.
- Offence-period test: conditional on the total events, the number inside is binomial with
  probability T_in·RR / (T_in·RR + T_out); exact interval and p-value as above, for the 16-ship and
  18-ship sets.
- Flag table: Clopper–Pearson 95% intervals for sensitivity and false-positive rate.

## 2. Leave-one-out

The conditional rate ratio and the mean-rate ratio are recomputed leaving out, in turn, each
convicted ship with an AIS-off event (Evridiki, Kriti Ruby, Good Heart), and for the offence-period
test leaving out Evridiki.

## 3. Balance

For convicted ships and controls: days at sea in the window, number of port visits in the window,
flag, and the U.S. coast of the arrival (Atlantic, Gulf of Mexico, Pacific including Alaska and
Hawaii, Caribbean, Pacific islands), taken from the port visit at the anchor date.

## 4. Seed redraws

The control draw for all 21 matched sets is repeated three times with independent seeds
("20261115-redraw{k}-{ship}", k = 1, 2, 3), using the unchanged procedure (same class, foreign
flag, confidence-4 U.S. EEZ port visit within ±15 days, 40 candidates, ten nearest on log days at
sea). Outcomes for each redrawn set are pulled only after the set is fixed. The conditional rate
ratio, its exact interval and the share of controls with an event are reported for each redraw.

No threshold is set; all results are reported.
