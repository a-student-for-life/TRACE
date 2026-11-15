# TRACE case count (revised 15 Nov 2026)

## Method

Every DOJ Environmental Crimes Section bulletin from January 2016 to September 2026 was read:

- **85 monthly PDF bulletins, Jan 2016 to Apr 2023**, from DOJ's archive index
  (justice.gov/archives/enrd/selected-publications/environmental-crimes-monthly-bulletins).
  Converted to text with `pdftotext`.
- **About 95 web bulletins, Dec 2020 to Sep 2026**, from the current and archived bulletin pages.

From each one, every case write-up that mentions APPS, an oil record book, or oily, bilge or sludge
waste was extracted. These were grouped by ship and the detection date (the Coast Guard
inspection or boarding) taken from the text. Cases prosecuted in 2016 that were detected in 2015
are included. Ships detected in 2014 or earlier are not.

## Commercial ships with an oily-waste case, US detection 2015 onward

| Detection year (from the bulletins; some approximate) | Ships | Count |
| --- | --- | --- |
| 2015 | Cielo (d'Amico), Green Sky, Gallia Graeca, Cornelia, Ocean Hope, Stavanger Blossom, BBC Magellan, one Aquarosa Shipping ship (name to confirm) | 8 |
| 2016 | ETC Mena, Nils B, B. Sky | 3 |
| 2017 | Atlantic Oasis, Nave Cielo, Sea Faith, Nicos I.V., Ocean Princess | 5 |
| 2018 | Ridgebury Alexandra Z, Achilleus | 2 |
| 2019 | Nederland Reefer, Evridiki, Zao Galaxy, Kota Harum, Pac Antares, Topaz Express, CMA CGM Amazon, Algoma Strongfield | 8 |
| 2020 | Protefs, Diamond Queen | 2 |
| 2021 | Joanna, Gannet Bulker, Clipper Saturn, Longshore, one ship in the Kompaniets case (name to confirm) | 5 |
| 2022 | Donald, Galissas, Kriti Ruby, Star Maia, Swift Winchester | 5 |
| 2023 | Suhar, Good Heart, PS Dream | 3 |
| 2024 to 2026 | MSC Samira III | 1 |
| **Total** | | **42** |

Possible additions: Artvin (prosecuted 2015–16; detection may be 2014) and any separate ship in
the Fafalios case. Excluded: cruise ships (Princess), fishing vessels (Fukuichi Maru No. 112,
Yuh Fa No. 201, Hai Soon 39, Native Sun, Sea Harvest, Pacific Breeze, East West Seafoods,
Pac Antares-related fishing entries), Marguerita (detected 2014), and individual-only cases
with no ship.

## Usable

The pilot resolved 84% of ships by name, and IMO numbers from court records should push this to
about 90%. GFW's satellite AIS is thinner in 2015 than later, so some 2015 ships may drop out on
coverage. **Expected usable ships: about 35 to 38.**

## Against the pre-set rule

The plan: 40 or more usable, go; 25 to 39, descriptive study only. **The count sits just under
the threshold.** Power for AUC 0.60 is about 50% at 37 ships.

## Extending to detections from 2013 (checked)

The bulletins from Aug 2013 to Aug 2015 were also read: 29 PDFs, from the 2019 archived index on
the Wayback Machine. Sep to Dec 2015 are missing because those files are no longer on the DOJ site.

| Detection year | Additional ships | Count |
| --- | --- | --- |
| 2015 (addition) | Murcia Carrier | 1 |
| 2014 | Selene Leader, Marigola, City of Tokyo, Trident Navigator, Marguerita, Artvin (date to confirm) | 6 |
| 2013 | Bulk Victory, Neameh, Thetis, Antonis G. Pappadakis, Bellavia and/or Lindavia (Dauelsberg case) | 5 to 6 |
| 2012 (borderline; GFW starts Jan 2012) | Bow Lind | 1 |
| **Added** | | **about 13 to 14** |

Excluded: Noble Discoverer (drilling ship, 2012) and non-ship cases.

**Total, detections 2013 to 2025: about 55 ships** (42 + 13 to 14), plus perhaps 2 to 4 more
in the missing Sep to Dec 2015 bulletins.

**Expected usable: about 45 to 50.** GFW's satellite AIS was thinner in 2013 and 2014, so more of
the early ships may fail on coverage.

## Power at 45 to 50 usable ships (one primary outcome, 10 controls each)

| True effect | Power at 45 | Power at 50 |
| --- | --- | --- |
| AUC 0.60 (small) | about 56% | about 61% |
| AUC 0.65 (moderate) | about 89% | about 92% |

The study can reliably detect a moderate AIS signature. It would miss a small one about half
the time.

## Identity check on every named ship (`pilot/identity_all.py`, 15 Nov 2026)

| Step | Ships |
| --- | --- |
| Convicted commercial ships found in DOJ bulletins, detections 2012 to 2025 | 56 |
| ...with a ship name in the bulletins | 54 |
| ...matched to one GFW identity with a US arrival near the detection date, automatically | 40 |
| ...plus ships fixable by IMO number or a corrected date (Ridgebury Alexandra Z, Nils B, Lindavia, Longshore, Ocean Princess, Ocean Hope, Bulk Victory) | 47 |
| Not in GFW under any name tried (Star Maia, Gallia Graeca, Stavanger Blossom, BBC Magellan, Marguerita, Antonis G. Pappadakis, Bellavia) | 7 |

## The constraint that decides it: AIS-off events start in 2017

GFW's AIS-off (gap) events dataset has **no events before 1 Jan 2017**. Checked worldwide: 0 events
in Dec 2016, 1,550 in 1 to 10 Jan 2017. Loitering and port-visit events go back to 2012.

Ships whose 180-day window falls inside the AIS-off data (anchor on or after Jul 2017): **27**,
plus Nave Cielo (the bulletin says boarded Dec 2017) and Atlantic Oasis (May 2017; partial window).
**About 28 to 29 ships can be measured on the primary outcome (H1, AIS-off).** All 47 can be
measured on loitering.

Power for H1 at 28 ships (10 controls each, alpha 0.05): about 37% for AUC 0.60, 71% for 0.65,
92% for 0.70. Under the pre-set rule (25 to 39 usable), this is a **descriptive study only**.
