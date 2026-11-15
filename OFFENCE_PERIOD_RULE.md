# Offence-period test

Written and committed before any AIS-off event outside the 180-day windows is pulled for a
convicted ship. The 180-day outcomes of the 21 analysed ships are already known (three ships had
events: Kriti Ruby, Evridiki, Good Heart), so this test is descriptive and is reported as such.

## Question

Did convicted ships go dark during the period in which the court record says they discharged oil,
or falsified the Oil Record Book, more often than at other times?

## Offence period

For each of the 21 analysed ships, the offence period is taken from the ECS bulletins, the DOJ
press release or ENRD case page for the same case, in that order of preference, and recorded
verbatim with its source in `pilot/out/offence_periods.csv`:

1. A stated discharge period ("between May and September 2022"): from the first day of the first
   month to the last day of the last month.
2. A stated set of dated discharges: from the first to the last date.
3. Only "on the voyage to" the U.S. arrival, or no period: recorded as not stated; the ship is
   left out of this test.

The offence period is clipped to end at the anchor (the U.S. arrival at which the ship was caught).

## Measurement

For each ship with a stated period, intentional AIS-off events (same Global Fishing Watch dataset
and filter as the main outcome) are pulled from 365 days before the anchor to the anchor. Days at
sea are counted as in the main analysis. Two numbers are reported per ship: events per 30 days at
sea inside the offence period, and events per 30 days at sea in the rest of that 365-day span.

## Summary

Pooled over ships: total events and total days at sea inside and outside offence periods, and the
ratio of the two rates, with a 95% interval from 2,000 bootstrap resamples of ships. Each event of
the three ships that went dark is classed as inside or outside its ship's offence period. No
significance threshold is set in advance; with few ships the result is read as descriptive.
