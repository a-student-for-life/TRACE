"""Identity and coverage check for every named convicted ship (pilot/all_frame.csv).

Run from the repository root:  python3 -I pilot/identity_all.py

For each ship:
1. GFW vessel search by name, with match criteria, so renamed ships match on former names.
   Candidates are grouped by IMO (or AIS id when no IMO is known) and must have been
   transmitting on the approximate detection date.
2. For each candidate, port visits (confidence 3-4) are pulled around the approximate date to find a
   US arrival (US states and territories). A ship counts as resolved when exactly one candidate
   has such an arrival.
3. For a resolved ship, days at sea in the 180 days before that arrival (window minus port time).

As in the pilot, only identity records and port visits are used. No AIS-off, loitering or
encounter event is pulled for any convicted ship.

Writes pilot/out/identity_all.csv.
"""

from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from trace.gfw import GFW, DATASETS  # noqa: E402

_spec = importlib.util.spec_from_file_location("gp", REPO / "pilot" / "gfw_pilot.py")
gp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gp)
norm, parse, coverage = gp.norm, gp.parse, gp.coverage


def candidates(g: GFW, name: str, when: dt.datetime) -> list[dict]:
    body = g.get("/vessels/search", [("query", name), ("datasets[0]", DATASETS["identity"]),
                                     ("limit", "25"), ("includes[0]", "MATCH_CRITERIA")])
    groups: dict[str, dict] = {}
    for e in body.get("entries", []):
        regs = e.get("registryInfo") or []
        srs = e.get("selfReportedInfo") or []
        mc_names = {norm(m.get("value")) for c in (e.get("matchCriteria") or [])
                    for m in (c.get("matches") or []) if "hipname" in (m.get("property") or "")}
        if not (any(norm(x.get("shipname")) == norm(name) for x in srs + regs) or norm(name) in mc_names):
            continue
        for s in srs:
            t0, t1 = s.get("transmissionDateFrom"), s.get("transmissionDateTo")
            if not (t0 and t1 and parse(t0) - dt.timedelta(days=200) <= when <= parse(t1) + dt.timedelta(days=30)):
                continue
            imo = s.get("imo") or next((r.get("imo") for r in regs if r.get("imo")), None)
            key = imo or s.get("id")
            grp = groups.setdefault(key, {"imo": imo or "", "vessel_ids": [], "types": set()})
            grp["vessel_ids"].append(s.get("id"))
            grp["types"].update(x for r in regs for x in (r.get("geartypes") or []))
    return list(groups.values())


def main() -> None:
    g = GFW()
    frame = list(csv.DictReader(open(REPO / "pilot" / "all_frame.csv")))
    out = []
    for r in frame:
        approx = dt.datetime.fromisoformat(r["approx_detection_date"]).replace(tzinfo=dt.timezone.utc)
        cands = [c for c in candidates(g, r["name"], approx) if "FISHING" not in {t.upper() for t in c["types"]}]
        with_us = []
        for c in cands:
            cov = coverage(g, {"vessel_ids": c["vessel_ids"]}, approx, r["date_precision"])
            if cov.get("us_arrival"):
                with_us.append((c, cov))
        if len(with_us) > 1:  # tie-break: arrival nearest the approximate date, if clearly nearest
            with_us.sort(key=lambda x: abs(int(x[1]["days_from_approx"])))
            if abs(int(with_us[1][1]["days_from_approx"])) - abs(int(with_us[0][1]["days_from_approx"])) >= 60:
                with_us = with_us[:1]
        if not cands:
            status, c, cov = "not_found", None, {}
        elif len(with_us) == 1:
            c, cov = with_us[0]
            status = "resolved"
        elif not with_us:
            status, c, cov = "found_no_us_arrival", None, {}
        else:
            status, c, cov = "ambiguous", None, {}
        row = {"name": r["name"], "approx_detection_date": r["approx_detection_date"],
               "date_precision": r["date_precision"], "status": status, "n_candidates": len(cands),
               "imo": c["imo"] if c else "", "us_arrival": cov.get("us_arrival", ""),
               "us_port": cov.get("us_port", ""), "days_from_approx": cov.get("days_from_approx", ""),
               "port_calls_180d": cov.get("port_calls_180d", ""),
               "days_at_sea_180d": cov.get("days_at_sea_180d", "")}
        out.append(row)
        print(f"{r['name']:<24}{status:<22}{row['imo']:<9}{row['us_arrival']:<11}"
              f"{str(row['days_from_approx']):>6} {row['days_at_sea_180d']}", flush=True)
    (REPO / "pilot" / "out").mkdir(exist_ok=True)
    with open(REPO / "pilot" / "out" / "identity_all.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(g.status())


if __name__ == "__main__":
    main()
