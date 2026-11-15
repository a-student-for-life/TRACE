# TRACE first look: analysis fixed before any convicted ship's outcome is pulled

Written and committed 15 Nov 2026, before `pilot/first_look.py` pulls any AIS-off or loitering event
for a convicted ship. The git commit time of this file is the proof of order. Nothing below may
change after the data are seen; any change goes into DEVIATIONS.md with a date.

## Question

Is the AIS-off signal for convicted ships none/low, or moderate or larger?

## Cases

Ships in `pilot/out/identity_all.csv` with one resolved GFW identity, plus the four fixed by IMO
or date (Ridgebury Alexandra Z, Longshore, Ocean Princess, and Nave Cielo, whose bulletin gives a
December 2017 boarding). The anchor is the US port arrival (port visit, confidence 3 to 4) nearest
the approximate detection date. A ship is included only if its 180-day window lies entirely on or
after 1 Jan 2017, when GFW's AIS-off data begin.

## Controls (10 per case)

- Pool: foreign-flag ships of the same GFW vessel class (`cargo` or `other_non_fishing`, as GFW
  labels the case) with a confidence-4 port visit in the US EEZ within 15 days either side of the
  case's anchor. Convicted ships are excluded.
- From up to 40 randomly drawn pool ships (seed 20261115), the 10 nearest to the case in log days
  at sea in their own 180-day window are kept. This is the exposure match.
- A control's anchor is its own US port visit.

## Outcomes (window: 180 days before the anchor)

- **Primary:** GFW intentional AIS-off events (`gap-intentional-disabling=true`) starting in the
  window, per 30 days at sea.
- **Secondary (exploratory):** GFW loitering events per 30 days at sea, and total AIS-off hours.

## Statistics

- AUC = mean over matched sets of the case's rank among its set, scaled 0 to 1, ties averaged.
  Within-set permutation test, 10,000 permutations, two-sided.
- Rate ratio = mean case rate divided by mean control rate. 95% CI from 2,000 bootstrap
  resamples of matched sets.
- Share of cases with at least one AIS-off event, against the share of controls.

## Reading rule (fixed now)

| Rate ratio estimate and 95% CI | Signal |
| --- | --- |
| Point estimate 3 or more, and CI lower bound above 1 | Moderate or larger: a standalone paper is worth writing |
| Point estimate 1.5 to 3, or CI lower bound at or below 1 with point estimate 3 or more | Possible but unproven: short communication or WAKE section |
| Point estimate below 1.5 | Low or none |

These results are labelled exploratory in any paper. They came after the pilot and power work
showed a full confirmatory design was underpowered.
