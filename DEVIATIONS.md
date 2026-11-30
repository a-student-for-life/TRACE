# Deviations from the TRACE study plan

Every departure from the original study plan (15 Nov 2026, kept outside this repository) and,
later, from `FIRST_LOOK_PLAN.md`, with its date and reason. Results are reported whatever they show.

| # | Date | Deviation | Reason |
| --- | --- | --- | --- |
| 1 | 2026-11-15 | (Proposed, for Janice to confirm) Going ahead to Stage A although the pilot's coverage rule narrowly failed (9 of 15 sampled ships with 90+ days at sea; the rule asked for 10) | 3 of the 6 failures were name-matching failures, fixed by taking IMO numbers from court records; the other 3 had 73 to 88 days at sea because of time in port, not missing AIS. Exposure is controlled by matching in Stage B. See `pilot/PILOT_REPORT.md`. |
| 2 | 2026-11-15 | Ships identified by IMO from the court record first, GFW name search second | The pilot found renamed ships and common names that name search alone cannot resolve |
| 3 | 2026-11-15 | (Superseded) Detection window starts 1 Jan 2013 instead of 1 Jan 2015 | A full read of DOJ bulletins found 42 ships for 2015 to 2025, just under the 40-usable threshold. GFW data start in 2012, so 2013 and 2014 detections are measurable. Decided before any outcome was pulled. See `pilot/CASE_COUNT.md`. |
| 4 | 2026-11-15 | Deviation 3 superseded: the case set covers detections from 2012, but only ships whose 180-day window begins on or after 1 Jan 2017 are compared | GFW intentional AIS-off events begin on 1 Jan 2017 (`pilot/CASE_COUNT.md`). The comparison followed `FIRST_LOOK_PLAN.md`. |
| 5 | 2026-11-15 | Three ships removed from the case set after the first-look outcomes were known: Nicos I.V. (Oil Pollution Act and Clean Water Act, not APPS), Ocean Princess (APPS case about non-compliant fuel, not oily waste) and Algoma Strongfield (negligent Clean Water Act violation, not APPS). Analysed sets fall from 27 to 24. | Found while preparing a manual check of 10 random cases against the bulletins: these three do not meet the inclusion rule (an APPS conviction for an oily-waste offence) that was set before any outcome was pulled. All three had zero AIS-off events, so the correction strengthens the result; the paper reports the original 27-set result as a sensitivity analysis and discloses when and how the errors were found. |

## 6. Anchor and identity audit (after outcomes were known)

A manual check of 10 random cases against the court documents (`pilot/MANUAL_CHECK_10.md`) found
one wrong identity and two anchors that did not match the detection date. All ships near the
comparison were then audited under a rule committed before any outcome was pulled for a changed
anchor (`ANCHOR_AUDIT_RULE.md`, `pilot/out/anchor_audit.csv`). Of 27 ships examined, 13 were
confirmed, 9 had their anchor moved to the arrival the court record describes, 3 were dropped
(Joanna: wrong identity; Sea Faith: corrected window begins in 2016; Longshore: no U.S. call within
45 days of the stated discharge period) and 2 stayed ineligible. The audited comparison
(`pilot/audit_rerun.py`, 21 sets) is the main result; the 24-set and 27-set results become
sensitivity analyses. Under the audited anchors, Ridgebury Alexandra Z, previously one of four
convicted ships with AIS-off events, has none in its corrected window.

## 7. Full check of the case list

The 26 included cases not covered by the anchor audit were checked against the bulletin text and,
where the bulletins were not held locally, DOJ releases. Two errors were found, neither affecting
any analysed ship: the unnamed "Kompaniets case" is the Gannet Bulker case (same chief engineer,
discharge and tip) and was a duplicate, now merged; and the unnamed "Aquarosa Shipping case" is
the M/V Aquarosa, charged in 2011 (No. 11-CR-00652, D. Md.), so detected before 2012 and excluded.
The case set is 51 ships, all named. Star Maia (2022) meets the rule but was not found in the AIS
identity records under its name.

## 8. All-gaps analysis (ROBUSTNESS_RULE.md, part B) could not be run as intended

The public Global Fishing Watch gaps dataset returns only gaps that meet its intentional-disabling
criteria: a query without the filter returns the same events as one with it, and a query for
non-intentional gaps returns none (checked on Evridiki and a control). Part B therefore reproduces
the main result exactly and is not reported as a separate check. Shorter gaps and gaps near shore
are not available from the public API, which is stated as a limitation.

## 9. Exact conditional intervals replace the bootstrap (after review)

An external review pointed out that a percentile bootstrap is unreliable with three convicted ships
with events. The main result is now reported with exact conditional methods stratified by matched
set (`REVIEW_ANALYSIS_RULE.md`, `pilot/review_exact.py`): conditional logistic regression for the
binary outcome (main result), and a conditional Poisson model for event counts, which treats a
ship's events as independent and so understates uncertainty here. The bootstrap intervals remain in
the versions table. Leave-one-out estimates, a balance table and three redrawn control sets were
added under the same rule, committed before the redrawn sets' outcomes were pulled.

The review also found an error in the paper: it stated that both corrections (deviations 5 and 6)
moved the result towards no difference. Deviation 5 moved it away (rate ratio 2.2 to 2.9, p 0.17 to
0.04); deviation 6 moved it back (2.0, p 0.53). The paper now says so.

## 10. Arrival-coast sensitivity check (third review)

Added after a third review pointed to the arrival-coast imbalance in the balance table. The rule
(`COAST_SENSITIVITY_RULE.md`) was committed before the check was run and uses only data already in
the repository. Each set was restricted to controls arriving on the same U.S. coast as the convicted
ship; Evridiki and Zao Galaxy had none and dropped out, leaving 19 sets and 69 controls. Conditional
odds ratio 1.4 (exact 95% CI 0.11–12.7). Reported as a sensitivity check beside the main result.
The paper also now states that commit times are set by the author's machine and show the order of
work without independently proving it.

Note on 10: the coast check as written dropped only sets with no same-coast control, which relaxes
the design's minimum of five controls per set. Applying that minimum leaves six sets, 41 controls and
no convicted ship with an AIS-off event, so the check cannot be estimated under the full rule. The
paper states both.
