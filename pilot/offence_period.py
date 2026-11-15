"""Offence-period test, implementing OFFENCE_PERIOD_RULE.md (committed before this ran).

Run from the repository root:  python3 -I pilot/offence_period.py
"""

from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from trace.gfw import GFW, DATASETS  # noqa: E402

_ar = importlib.util.spec_from_file_location("ar", REPO / "pilot" / "audit_rerun.py")
ar = importlib.util.module_from_spec(_ar)
_ar.loader.exec_module(ar)
fl, gp = ar.fl, ar.gp
P = fl.P
OUT = REPO / "pilot" / "out"
DATA_START = dt.date(2017, 1, 1)
UTC = dt.timezone.utc


def dtm(d):
    return dt.datetime.combine(d, dt.time(), UTC)


def sea_days(port_iv, s, e):
    """Days in [s, e) not covered by port visits."""
    if e <= s:
        return 0.0
    iv = sorted((max(a, s), min(b, e)) for a, b in port_iv if b > s and a < e)
    tot, cs, ce = 0.0, None, None
    for a, b in iv:
        if ce is None or a > ce:
            if ce is not None:
                tot += (ce - cs).total_seconds()
            cs, ce = a, b
        else:
            ce = max(ce, b)
    if ce is not None:
        tot += (ce - cs).total_seconds()
    return max((e - s).total_seconds() - tot, 0.0) / 86400


def main():
    g = GFW()
    ident = {r["name"]: r for r in csv.DictReader(open(OUT / "identity_all.csv"))}
    audit = {r["ship"]: r for r in csv.DictReader(open(OUT / "anchor_audit.csv"))}
    periods = [r for r in csv.DictReader(open(OUT / "offence_periods.csv")) if r["period_start"]]
    analysed = {r["set"] for r in csv.DictReader(open(OUT / "audit_sets.csv")) if r["role"] == "case"}
    rows, events = [], []
    for r in periods:
        name = r["ship"]
        assert name in analysed, name
        anchor = dt.date.fromisoformat(audit[name]["new_anchor"])
        imo = ar.FIX_IMO.get(name) or ident[name]["imo"]
        ids = ar.ids_for(g, name, imo, anchor)
        span_s = dtm(max(anchor - dt.timedelta(days=365), DATA_START))
        span_e = dtm(anchor)
        off_s = max(dtm(dt.date.fromisoformat(r["period_start"])), span_s)
        off_e = min(dtm(dt.date.fromisoformat(r["period_end"]) + dt.timedelta(days=1)), span_e)
        pv = gp.port_visits(g, ids, span_s.date(), anchor)
        port_iv = [(P(v["start"]), P(v["end"])) for v in pv if v.get("end")]
        total = sea_days(port_iv, span_s, span_e)
        inside = sea_days(port_iv, off_s, off_e) if off_e > off_s else 0.0
        gaps = g.get_all("/events", [("datasets[0]", DATASETS["gaps"]), ("gap-intentional-disabling", "true")]
                         + [(f"vessels[{i}]", v) for i, v in enumerate(ids)]
                         + [("start-date", span_s.date().isoformat()), ("end-date", anchor.isoformat())])
        n_in = n_out = 0
        for x in gaps:
            t = P(x["start"])
            if not (span_s <= t < span_e):
                continue
            where = "inside" if off_s <= t < off_e else "outside"
            n_in += where == "inside"
            n_out += where == "outside"
            hrs = (P(x["end"]) - t).total_seconds() / 3600 if x.get("end") else None
            events.append([name, t.date().isoformat(), round(hrs, 1) if hrs else "", where,
                           (anchor - t.date()).days])
        rows.append([name, anchor.isoformat(), span_s.date().isoformat(), off_s.date().isoformat(),
                     (off_e - dt.timedelta(days=1)).date().isoformat() if off_e > off_s else "",
                     round(inside, 1), round(total - inside, 1), n_in, n_out])
        print(rows[-1], flush=True)

    with open(OUT / "offence_period_ships.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ship", "anchor", "span_start", "offence_start_clipped", "offence_end_clipped",
                    "sea_days_inside", "sea_days_outside", "events_inside", "events_outside"])
        w.writerows(rows)
    with open(OUT / "offence_period_events.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ship", "event_start", "hours", "inside_offence_period", "days_before_anchor"])
        w.writerows(events)

    def pooled(rs):
        di = sum(x[5] for x in rs); do = sum(x[6] for x in rs)
        ei = sum(x[7] for x in rs); eo = sum(x[8] for x in rs)
        ri = 30 * ei / di if di else float("nan"); ro = 30 * eo / do if do else float("nan")
        return ei, di, eo, do, ri, ro, (ri / ro if ro else float("inf"))
    ei, di, eo, do, ri, ro, rr = pooled(rows)
    rng = random.Random(fl.SEED)
    boots = []
    for _ in range(2000):
        rs = [rng.choice(rows) for _ in rows]
        b = pooled(rs)
        if b[5] > 0:
            boots.append(b[6])
    boots.sort()
    res = {"ships": len(rows), "events_inside": ei, "sea_days_inside": round(di, 1),
           "events_outside": eo, "sea_days_outside": round(do, 1),
           "rate_inside_per30": round(ri, 4), "rate_outside_per30": round(ro, 4), "rate_ratio": round(rr, 2),
           "rate_ratio_ci95": [round(boots[int(0.025 * len(boots))], 2), round(boots[int(0.975 * len(boots)) - 1], 2)]
           if boots else None,
           "bootstrap_resamples_with_outside_events": len(boots),
           "ships_with_inside_event": sum(1 for x in rows if x[7]),
           "ships_with_outside_event": sum(1 for x in rows if x[8])}
    (OUT / "offence_period_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    for e in events:
        print(e)
    print(g.status())


if __name__ == "__main__":
    main()
