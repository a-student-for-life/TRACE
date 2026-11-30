# Arrival-coast sensitivity check (third review)

Written before the result below is computed. It uses only data already in the repository
(`pilot/out/audit_sets.csv` for outcomes, `pilot/out/review_balance.csv` for each ship's arrival coast);
no new data are pulled.

## Why

The balance table shows that convicted ships and their controls differ in U.S. arrival coast. The
review asked for a crude check that matches on coast.

## Rule

1. Coasts are grouped into three: Atlantic; Gulf of Mexico; Pacific (the labels "Pacific",
   "Pacific (Hawaii)" and "Pacific islands" are merged).
2. In each of the 21 audited matched sets, keep the convicted ship and only those controls whose
   arrival coast is in the same group as the convicted ship's.
3. A set with no same-coast control is dropped.
4. Re-run the main analyses exactly as in `REVIEW_ANALYSIS_RULE.md` on the restricted sets: the exact
   conditional odds ratio for any AIS-off event (primary) and the exact conditional rate ratio.
5. Report the number of sets and controls kept, and which sets were dropped.

## Reading

This is a sensitivity check, not a new primary result. It is reported beside the main result
whatever it shows. If the dropped sets include a convicted ship with an AIS-off event, the text
says so, because the check then partly repeats the leave-one-out analysis.
