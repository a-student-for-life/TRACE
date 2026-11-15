"""TRACE Stage 0 pilot: identity, coverage and event-type checks against GFW.

Run from the repository root:  python3 -I pilot/gfw_pilot.py

What it does (and deliberately does NOT do):
1. Identity: for every ship in pilot/pilot_frame.csv, search GFW by name and record how many
   AIS identities match, and whether exactly one IMO number covers the detection date.
2. Coverage: for each resolved ship, pull PORT VISITS ONLY (confidence 3-4) for the 180 days
   before the US arrival nearest the approximate detection date, and compute days at sea.
   No AIS-off, loitering or encounter event is pulled for any convicted ship here, so the
   pilot cannot bias the analysis plan.
3. Event types for non-fishing ships: pull a sample of worldwide AIS-off and loitering events
   for tankers and cargo ships (none of them pilot ships) to confirm GFW returns both.

Writes pilot/out/identity.csv, pilot/out/coverage.csv, pilot/out/event_types.json.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from trace.gfw import GFW, DATASETS  # noqa: E402

OUT = REPO / "pilot" / "out"
SEED = 20261115
WINDOW_DAYS = 180
NON_FISHING = {"other_non_fishing", "cargo", "tanker", "carrier", "bunker", "bunker_or_tanker",
               "cargo_or_tanker", "passenger", "other"}


def norm(s: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def parse(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


US_FLAGS = {"USA", "GUM", "PRI", "VIR", "ASM", "MNP"}  # US ports incl. territories


def identity(g: GFW, name: str, when: dt.datetime) -> dict:
    """Candidates whose self-reported OR registry name matches; grouped by IMO (else AIS id)."""
    body = g.get("/vessels/search", [("query", name), ("datasets[0]", DATASETS["identity"]),
                                     ("limit", "25")])
    groups: dict[str, dict] = {}
    for e in body.get("entries", []):
        regs = e.get("registryInfo") or []
        srs = e.get("selfReportedInfo") or []
        if not any(norm(x.get("shipname")) == norm(name) for x in srs + regs):
            continue
        for s in srs:
            t0, t1 = s.get("transmissionDateFrom"), s.get("transmissionDateTo")
            if not (t0 and t1 and parse(t0) <= when <= parse(t1)):
                continue
            imo = s.get("imo") or next((r.get("imo") for r in regs if r.get("imo")), None)
            key = imo or s.get("id")
            grp = groups.setdefault(key, {"imo": imo or "", "vessel_ids": [], "mmsi": set(), "flag": set(),
                                          "gt": None, "type": set()})
            grp["vessel_ids"].append(s.get("id"))
            grp["mmsi"].add(s.get("ssvid") or "")
            grp["flag"].add(s.get("flag") or "")
            grp["gt"] = grp["gt"] or next((r.get("tonnageGt") for r in regs if r.get("tonnageGt")), None)
            grp["type"].update(x for r in regs for x in (r.get("geartypes") or []))
    return {"groups": list(groups.values())}


def port_visits(g: GFW, vessel_ids: list[str], start: dt.date, end: dt.date) -> list[dict]:
    params = [("datasets[0]", DATASETS["port_visits"]), ("start-date", start.isoformat()),
              ("end-date", end.isoformat()), ("confidences[0]", "3"), ("confidences[1]", "4")]
    params += [(f"vessels[{i}]", v) for i, v in enumerate(vessel_ids)]
    return g.get_all("/events", params)


def coverage(g: GFW, ident: dict, approx: dt.datetime, precision: str) -> dict:
    # Search for the US arrival nearest the approximate date (wider search for year-only dates).
    span = 400 if precision == "year" else 60
    s, e = (approx - dt.timedelta(days=span)).date(), (approx + dt.timedelta(days=span)).date()
    pv = port_visits(g, ident["vessel_ids"], s, e)
    us = [v for v in pv if ((v.get("port_visit") or {}).get("intermediateAnchorage") or {}).get("flag") in US_FLAGS]
    if not us:
        return {"us_arrival": "", "us_port": "", "days_from_approx": "", "port_calls_180d": "",
                "days_in_port_180d": "", "days_at_sea_180d": "", "window_starts_after_first_ais": ""}
    near = min(us, key=lambda v: abs(parse(v["start"]) - approx))
    anchor = parse(near["start"])
    w0 = anchor - dt.timedelta(days=WINDOW_DAYS)
    pv_w = port_visits(g, ident["vessel_ids"], w0.date(), anchor.date())
    # union of in-port intervals clipped to the window
    iv = sorted((max(parse(v["start"]), w0), min(parse(v["end"]), anchor)) for v in pv_w)
    in_port = dt.timedelta(0)
    cur_s = cur_e = None
    for a, b in iv:
        if b <= a:
            continue
        if cur_e is None or a > cur_e:
            if cur_e is not None:
                in_port += cur_e - cur_s
            cur_s, cur_e = a, b
        else:
            cur_e = max(cur_e, b)
    if cur_e is not None:
        in_port += cur_e - cur_s
    days_port = in_port.total_seconds() / 86400
    return {"us_arrival": anchor.date().isoformat(),
            "us_port": ((near.get("port_visit") or {}).get("intermediateAnchorage") or {}).get("name") or "",
            "days_from_approx": (anchor - approx).days,
            "port_calls_180d": len(pv_w), "days_in_port_180d": round(days_port, 1),
            "days_at_sea_180d": round(WINDOW_DAYS - days_port, 1)}


def event_type_check(g: GFW, exclude_ids: set[str]) -> dict:
    out = {}
    for label, ds in [("gaps", DATASETS["gaps"]), ("loitering", DATASETS["loitering"])]:
        for vtype in ["CARGO", "OTHER", "BUNKER"]:
            params = [("datasets[0]", ds), ("start-date", "2023-01-01"), ("end-date", "2023-01-31"),
                      ("vessel-types[0]", vtype), ("limit", "50"), ("offset", "0")]
            if label == "gaps":
                params.append(("gap-intentional-disabling", "true"))
            try:
                body = g.get("/events", params)
                ev = [x for x in body.get("entries", []) if x.get("vessel", {}).get("id") not in exclude_ids]
                out[f"{label}_{vtype}"] = {"total_reported": body.get("total"),
                                           "returned": len(ev),
                                           "example_types": sorted({x.get("vessel", {}).get("type") for x in ev})[:5]}
            except Exception as ex:  # noqa: BLE001
                out[f"{label}_{vtype}"] = {"error": str(ex)[:300]}
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    g = GFW()
    frame = list(csv.DictReader(open(REPO / "pilot" / "pilot_frame.csv")))
    rows, all_ids = [], set()
    for r in frame:
        approx = dt.datetime.fromisoformat(r["approx_detection_date"]).replace(tzinfo=dt.timezone.utc)
        groups = identity(g, r["name"], approx)["groups"]
        # Keep candidates that arrived at a US port near the approximate detection date.
        cov_by = []
        for grp in groups:
            cov = coverage(g, {"vessel_ids": grp["vessel_ids"]}, approx, r["date_precision"])
            if cov.get("us_arrival"):
                cov_by.append((grp, cov))
        if len(groups) == 0:
            status, grp, cov = "not_found", None, {}
        elif len(cov_by) == 1:
            grp, cov = cov_by[0]
            status = "resolved_unique_name" if len(groups) == 1 else "resolved_by_us_arrival"
        elif len(cov_by) == 0:
            status, grp, cov = "no_us_arrival_found", None, {}
        else:
            status, grp, cov = "ambiguous", None, {}
        for gg in groups:
            all_ids.update(gg["vessel_ids"])
        row = {"name": r["name"], "approx_detection_date": r["approx_detection_date"],
               "date_precision": r["date_precision"], "status": status, "n_candidates": len(groups),
               "n_candidates_with_us_arrival": len(cov_by),
               "imo": grp["imo"] if grp else "", "mmsi": ";".join(sorted(grp["mmsi"])) if grp else "",
               "flag": ";".join(sorted(grp["flag"])) if grp else "", "gt": (grp["gt"] or "") if grp else "",
               "type": ";".join(sorted(grp["type"])) if grp else "", **cov}
        rows.append(row)
        print(f"{r['name']:<24} {status:<24} imo={row['imo']:<8} us={cov.get('us_arrival','')} "
              f"{cov.get('us_port','')} sea={cov.get('days_at_sea_180d','')}", flush=True)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with open(OUT / "coverage.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    sample = sorted(random.Random(SEED).sample(range(len(rows)), 15))
    (OUT / "sample15.json").write_text(json.dumps([rows[i]["name"] for i in sample], indent=1))
    et = event_type_check(g, all_ids)
    (OUT / "event_types.json").write_text(json.dumps(et, indent=1))
    print(json.dumps(et, indent=1))
    print(g.status())


if __name__ == "__main__":
    main()
