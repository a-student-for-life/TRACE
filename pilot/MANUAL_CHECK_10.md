# Manual check of 10 cases against the court documents

Ten of the 24 analysed ships were drawn at random (seed 20261115). For each, Janice Miranda compared
the case record used in the analysis with the bulletin text and DOJ sources, using a checking page
that showed both side by side, and answered four questions before seeing the AI tool's reading.

Questions: (1) Was someone convicted under APPS of an oil or oily-waste offence from this ship?
(2) Is it a commercial cargo ship or tanker? (3) Does the AIS class fit the type of ship the
bulletin describes? (4) Is the U.S. arrival used within about two weeks of the date or port the
bulletin gives?

| Ship | APPS oil | Type | Class fits | Date fits | AI tool's reading |
|---|---|---|---|---|---|
| Achilleus | Yes | Yes | Yes | Can't tell | Date off: bulletin 14 Aug 2018 (Charleston), anchor 1 Sep 2018 |
| Evridiki | Yes | Yes | Yes | Yes | Matches |
| Galissas | Yes | Yes | Yes | Yes | Matches |
| Joanna | Yes | Can't tell | Can't tell | No | Wrong ship: AIS match is a tanker in Asia; bulletin ship is a bulk carrier in Louisiana |
| Kriti Ruby | Yes | Yes | Yes | Yes | Matches |
| Nave Cielo | Yes | Yes | Yes | Yes | Matches |
| Pac Antares | Yes | Can't tell | Yes | Can't tell | Bulletin gives no date or port |
| Protefs | Yes | Can't tell | Yes | Yes | Matches |
| Sea Faith | Yes | Can't tell | Yes | Can't tell | Date off: discharges March 2017, anchor 26 Jan 2018 |
| Suhar | Yes | Can't tell | Yes | Yes | Matches |

The "Can't tell" answers on ship type reflect the checking page not explaining the vessel prefixes
(M/V motor vessel, M/T motor tanker, T/V tank vessel); all ten are commercial ships.

All ten ships met the inclusion rule. One identity error (Joanna) was found by both readers; two
anchor errors (Achilleus, Sea Faith) were found by the AI tool and left undecided by the manual check.
These findings led to the audit in `ANCHOR_AUDIT_RULE.md`.
