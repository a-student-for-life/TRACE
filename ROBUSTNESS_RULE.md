# Robustness analyses

Written and committed before any outcome below is pulled. All three are secondary to the main
comparison (`pilot/audit_rerun.py`) and to the offence-period test (`OFFENCE_PERIOD_RULE.md`).

## A. Offence-period test, extended

The offence-period test needs no matched controls, so ships outside the 21 matched sets can enter
when their anchor is fixed by `ANCHOR_AUDIT_RULE.md` or its readings, their offence period is
stated in the court record, and part of their 365-day span lies on or after 1 January 2017.
Two ships qualify:

- Sea Faith: anchor 19 March 2017 (first Texas visit after the stated discharges; dropped from the
  matched comparison because its 180-day window begins in 2016). Offence period 10 to 18 March 2017
  (ECS bulletin, March 2018). Its span begins on 1 January 2017.
- Longshore: anchor 22 February 2022 (first California visit after the stated period; dropped from
  the matched comparison because the visit is 53 days after the period, beyond the 45-day limit).
  Offence period October to December 2021 (ECS bulletin, October 2022).

Nederland Reefer and Atlantic Oasis have no stated period; Joanna has no AIS identity. The
extended test applies the unchanged procedure of `pilot/offence_period.py` to 18 ships and is
reported beside the 16-ship result.

## B. All AIS gaps

The main outcome counts only gaps that Global Fishing Watch marks as possible intentional
disabling. Here every gap event in the same dataset is counted, without that filter, for the
convicted ship and each control in the 21 matched sets (`pilot/out/audit_sets.csv`), in the same
180-day windows. Rate per 30 days at sea, AUC, permutation test and bootstrap rate ratio are
computed with the unchanged `analyse` function. Hours dark are summed in the same way.

## C. 90-day window

The primary outcome (intentional AIS-off events per 30 days at sea) is recomputed for the 90 days
before each anchor, for the same 21 matched sets and controls, with days at sea counted over the
same 90 days. Analysed with the unchanged `analyse` function.

## Reading

No threshold is set for these analyses. They are reported as checks on whether the main result
depends on the event filter, the window length, or the restriction to matched ships.
