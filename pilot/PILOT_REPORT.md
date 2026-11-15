# TRACE Stage 0 pilot report

Run 15 Nov 2026. Script: `pilot/gfw_pilot.py`. Outputs: `pilot/out/coverage.csv`,
`pilot/out/sample15.json`, `pilot/out/event_types.json`. GFW API use for the whole pilot:
about 120 requests (the self-imposed cap is 10,000 a day; GFW's limit is 50,000).

No AIS-off, loitering or encounter event was pulled for any convicted ship. Only identity
records and port visits were used for them, so nothing here reveals the study's outcomes.

## Verdict: conditional go

GFW works for these ships: most convicted ships can be identified automatically, and their
voyages before the US boarding are visible. The open question is the **number of cases**.
It can only be settled by the systematic case search in Stage A, which is cheap (about a week)
and is the next step anyway. If Stage A finds fewer than 40 usable ships, TRACE becomes a
descriptive study or a short paper, as the plan already says.

## 1. Case frame

A first search (the KKC list of APPS cases, which ends in 2021, plus DOJ releases found by web
search) gave **25 named commercial ships** with a detection between 2015 and 2023
(`pilot/pilot_frame.csv`). The frame is incomplete:

- The KKC list holds 28 cases from 2015 to 2021, but it is compiled by a whistleblower law firm
  and leans towards cases with awards. Some of its entries are not usable (a cruise ship, a fishing
  vessel, cases without a named ship).
- DOJ's current news search covers only releases from 20 Jan 2025 onward; older releases are in
  the archive and have to be found one by one.
- Several 2023 to 2025 cases were seen without the ship's name in the snippet (for example
  Prive Shipping, MSC Shipmanagement, a 2024 Eastern District of Louisiana bulk carrier).

**Estimate:** 45 to 75 usable ships for 2015 to 2025. This is a rough judgement, not a count.
Stage A will search DOJ's monthly Environmental Crimes Bulletins and the ENRD case pages
systematically.

## 2. Identity resolution (25 ships)

| Result | Ships |
| --- | --- |
| One GFW identity matched the name and arrived at a US port near the detection date | 18 |
| Several candidates; exactly one arrived at a US port near the detection date | 3 |
| Not found by name (renamed ship not matched) | 2 (Ridgebury Alexandra Z, Star Maia) |
| Several candidates, none or more than one with a US arrival | 2 (Joanna, a common name; Longshore) |

**21 of 25 (84%) resolved automatically by name alone.** The 4 failures need the IMO number
from the court record, which Stage A collects anyway. GFW keeps former names in its registry
records: for example "Galissas" is now listed under a later name but was still found.

## 3. Coverage in the 180 days before the US arrival

For the 21 resolved ships, days at sea (window minus time in port, confidence 3 to 4 port
visits) ranged from 57 to 151, median 118. **16 of 21 had 90 or more days at sea.**

The pre-set rule asked for 90 or more days at sea in at least 10 of a random 15. The random 15
(seed 20261115) gave **9 of 15**, one short. Of the 6 that failed, 3 are identity failures
(item 2), and 3 had 73 to 88 days at sea because they spent more time in port. They were not
invisible to GFW.

**What this check does not measure:** days at sea is not the same as satellite AIS visibility.
The plan's matching on visible days at sea handles that properly in Stage B.

Some anchor dates are uncertain. For ships with only a year in the frame, the nearest US
arrival can be the wrong one (Nicos I.V. matched an arrival 177 days from the guess). Stage A
takes the boarding date from the court record.

## 4. Event types for non-fishing ships

One week of worldwide events (1 to 8 Jan 2023), no pilot ships involved:

- **AIS-off (intentional) events** include `cargo` and `other_non_fishing` ships. Tankers appear
  as `other_non_fishing` in GFW's event records.
- **Loitering events** include `other_non_fishing` and `cargo` ships.

Both event types cover non-fishing ships, so H1 to H3 stay in Layer 1. Note that filtering by
`vessel-types=OTHER` returned nothing; Stage B therefore pulls events by vessel ID, which it
does anyway.

## 5. Power

From the plan's simulation: about 52% power for AUC 0.60 at 40 cases, 70% at 60 and 80% at 80
(one primary outcome). With 45 to 75 cases, H1 is the single primary outcome under the plan's rule.

## Deviations to record before Stage A

1. The coverage threshold narrowly failed (9 of 15 against 10 of 15). This is recorded, not
   hidden. Going ahead is a judgement: the failures come from name-only identity matching and
   from time in port, not from missing AIS. The proper exposure control is the matching in
   Stage B.
2. Ships are identified by IMO from the court record first, with GFW name search as a fallback.
