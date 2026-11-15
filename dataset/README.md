# TRACE court-evidence case set

Commercial ships convicted in U.S. federal courts of oil or oily-waste offences under the Act to
Prevent Pollution from Ships (33 U.S.C. §§ 1901–1915), detected 2012 to 2025, compiled from every
available issue of the U.S. Department of Justice Environmental Crimes Section monthly bulletin
(August 2013 to September 2026) and checked against DOJ press releases and ENRD case pages.

Companion to: Miranda, J., Tripathy, A. TRACE: Do Ships Convicted of Illegal Oil Discharge Switch
Off AIS? (manuscript). Code: https://github.com/a-student-for-life/TRACE

## Files

`trace_cases.csv` — every ship extracted from the bulletins (55 rows; 51 meet the inclusion rule).

| Column | Meaning |
|---|---|
| ship | Ship name as given in the bulletins |
| defendants_in_bulletins | Companies and individuals named in the case summaries |
| bulletin_issues_yyyy_mm | Bulletin issues in which the case appears |
| approx_detection_date | Detection date as first coded from the bulletin text |
| date_precision | Precision of that date (day, month, year) |
| meets_inclusion_rule | yes / no |
| exclusion_reason | Why a row fails the rule |

Inclusion rule: a commercial cargo ship, bulk carrier, tanker, container ship, car carrier or reefer;
at least one defendant convicted under APPS of an offence concerning oil or oily waste from the
ship; detection from 2012 onwards.

`trace_anchor_audit.csv` — for the 27 ships that could enter the AIS comparison, the U.S. arrival at
which the ship was caught, fixed from the court record under a written rule (`ANCHOR_AUDIT_RULE.md`
in the repository): the evidence and its source, the rule step applied, the date first used and the
corrected date, and the decision (confirmed, changed, dropped, ineligible).

`trace_offence_periods.csv` — for the 21 analysed ships, the period of discharge stated in the court
record, with the evidence and its source; blank where no period is stated.

`trace_detection_routes.csv` — for the 21 analysed ships, how the case came to light (crew report,
inspection, or spill observed in port), with the evidence and its source.

## Notes

- Bulletins for January to July 2013 were not included; those for September to December 2015 are
  no longer available from DOJ.
- The case set was compiled by script under written rules and checked against the case summaries
  and DOJ sources; corrections made during the study are listed in `DEVIATIONS.md` in the
  repository.
- Arrival dates were identified from Global Fishing Watch port-visit events and are released under
  the same non-commercial terms (CC BY-NC 4.0). Court-derived fields are from public U.S.
  government documents.

License: CC BY-NC 4.0.
