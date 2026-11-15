# Anchor and identity audit rule

Written and committed before any outcome is pulled for a changed anchor. It responds to a
manual check of 10 randomly drawn cases (seed 20261115) against the court documents, which found
one ship matched to the wrong AIS identity (Joanna) and two anchors that do not match the
detection date in the bulletins (Achilleus, Sea Faith). See `pilot/MANUAL_CHECK_10.md`.

## Ships covered

Every identified ship whose detection could fall on or after 1 July 2017, so that its 180-day
window could begin on or after 1 January 2017: the 24 analysed ships, the reefer dropped for having
fewer than five controls (Nederland Reefer), and the identified ships that were excluded only
because their window began before 2017 but whose detection was coded within a year of the cut-off
(Atlantic Oasis, ETC Mena). Ships detected in 2012 to 2015 are not re-examined, because no
plausible correction could bring their window past 1 January 2017.

## Detection evidence

For each ship, the detection date and place are taken from the Environmental Crimes Section
bulletins and, where these give neither, from the Department of Justice press release or ENRD case
page for the same case. The evidence is recorded verbatim with its source in
`pilot/out/anchor_audit.csv`. The detection event is, in order of preference: the U.S. port
arrival or Coast Guard boarding/inspection at which the offence came to light; failing that, the
end of the stated discharge period together with the stated port or federal district.

## Identity

The AIS identity must be consistent with the ship type the bulletin gives (tanker against cargo,
bulk, container, car carrier or reefer) and must have a U.S. port visit satisfying the anchor rule
below. If several AIS candidates share the name, the one satisfying both is used. If none does,
the ship is recorded as not found and dropped.

## Anchor

The anchor is the start of the U.S. port visit (Global Fishing Watch port-visit events, confidence
3 or 4, anchorage in a U.S. state or territory) that matches the detection event:

1. Day given: the visit whose start is closest to that day, within 14 days, preferring a visit at
   the stated port when the port is named.
2. Only month given: the visit at the stated port in that month; if no port is stated, the first
   U.S. visit in that month.
3. Only a discharge period and a port or district given: the first U.S. visit after the end of
   the discharge period, within 45 days, in the stated state or district.
4. If no visit satisfies the applicable step, or the sources give no date at all, the ship is
   dropped. No anchor is guessed from the bulletin's issue date.

## Eligibility and controls

The eligibility rule is unchanged: the 180-day window must begin on or after 1 January 2017.
Ships whose anchor is confirmed keep their existing matched set unchanged. Ships whose anchor
changes, or that become eligible, get a new matched set drawn by the unchanged procedure in
`pilot/first_look.py`, with a random generator seeded from the study seed and the ship's name
so that each new set does not depend on the others. Outcomes for new sets are pulled only after
the set is fixed. The analysis (`analyse` in `pilot/first_look.py`) is unchanged.

## Reporting

The audited result becomes the main result. The 24-set and 27-set results are reported as
sensitivity analyses, with the history of both corrections stated in the paper.

## Addendum: readings needed to apply the rule (committed before outcomes for changed anchors)

Applying the rule to the evidence required three readings that the text above leaves open. They
are fixed here before any outcome is pulled for a changed anchor.

1. Step 3, discharge period given to the month: the end of the period is taken to fall within the
   stated final month, so visits starting in that month count ("between June and September 2017"
   admits a visit starting on 7 September 2017).
2. Step 2, more than one visit at the stated port in the stated month: the first such visit is used,
   as in the no-port case.
3. Two dated port calls in the sources (Swift Winchester: Baton Rouge 25 August and Port Arthur
   7 September 2022): the visit nearest to either date within 14 days, which here is the same visit
   under both readings.

Pre-specified sensitivity analysis: the main result is recomputed with the alternative choice in
each case the rule leaves close (Kota Harum second Apra Harbor visit, 21 October 2019; MSC Samira
III second Philadelphia-area visit, 26 January 2025; Longshore retained at its San Diego arrival of
22 February 2022, which falls 53 days after the stated discharge period and so outside step 3's
45-day limit). For a ship whose original anchor equals the alternative, the original matched set
is reused.

The per-ship evidence and decisions are in `pilot/out/anchor_audit.csv`.
