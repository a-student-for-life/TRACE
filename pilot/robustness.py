"""Robustness analyses A to C, implementing ROBUSTNESS_RULE.md (committed before this ran).

Run from the repository root:  python3 -I pilot/robustness.py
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

_op = importlib.util.spec_from_file_location("op", REPO / "pilot" / "offence_period.py")
op = importlib.util.module_from_spec(_op)
_op.loader.exec_module(op)
ar, fl, gp, P, dtm, sea_days = op.ar, op.fl, op.gp, op.P, op.dtm, op.sea_days
OUT = REPO / "pilot" / "out"
WIN = fl.WIN

EXTRA = [  # ship, anchor, offence start, offence end (ROBUSTNESS_RULE.md, part A)
    ("SEA FAITH", "2017-03-19", "2017-03-10", "2017-03-18"),
    ("LONGSHORE", "2022-02-22", "2021-10-01", "2021-12-31"),
]


def gaps_for(g, ids, start, end, intentional):
    q = [("datasets[0]", DATASETS["gaps"])]
    if intentional:
        q.append(("gap-intentional-disabling", "true"))
    q += [(f"vessels[{i}]", v) for i, v in enumerate(ids)]
    q += [("start-date", start.isoformat()), ("end-date", end.isoformat())]
    return g.get_all("/events", q)


def offence_row(g, name, ids, anchor, p0, p1):
    span_s = dtm(max(anchor - dt.timedelta(days=365), op.DATA_START))
    span_e = dtm(anchor)
    off_s = max(dtm(p0), span_s)
    off_e = min(dtm(p1 + dt.timedelta(days=1)), span_e)
    pv = gp.port_visits(g, ids, span_s.date(), anchor)
    port_iv = [(P(v["start"]), P(v["end"])) for v in pv if v.get("end")]
    total = sea_days(port_iv, span_s, span_e)
    inside = sea_days(port_iv, off_s, off_e) if off_e > off_s else 0.0
    n_in = n_out = 0
    evs = []
    for x in gaps_for(g, ids, span_s.date(), anchor, True):
        t = P(x["start"])
        if not (span_s <= t < span_e):
            continue
        ins = off_s <= t < off_e
        n_in += ins
        n_out += not ins
        evs.append([name, t.date().isoformat(), "inside" if ins else "outside", (anchor - t.date()).days])
    return [name, anchor.isoformat(), span_s.date().isoformat(), round(inside, 1), round(total - inside, 1),
            n_in, n_out], evs


def pooled(rows):
    di = sum(r[3] for r in rows); do = sum(r[4] for r in rows)
    ei = sum(r[5] for r in rows); eo = sum(r[6] for r in rows)
    ri = 30 * ei / di; ro = 30 * eo / do
    return ei, di, eo, do, ri, ro, (ri / ro if ro else float("inf"))


def summarise(rows):
    ei, di, eo, do, ri, ro, rr = pooled(rows)
    rng = random.Random(fl.SEED)
    boots = sorted(b[6] for b in (pooled([rng.choice(rows) for _ in rows]) for _ in range(2000)) if b[5] > 0)
    return {"ships": len(rows), "events_inside": ei, "sea_days_inside": round(di, 1), "events_outside": eo,
            "sea_days_outside": round(do, 1), "rate_inside_per30": round(ri, 4), "rate_outside_per30": round(ro, 4),
            "rate_ratio": round(rr, 2),
            "rate_ratio_ci95": [round(boots[int(0.025 * len(boots))], 2), round(boots[int(0.975 * len(boots)) - 1], 2)]}


def main():
    g = GFW()
    ident = {r["name"]: r for r in csv.DictReader(open(OUT / "identity_all.csv"))}
    imo = lambda n: ar.FIX_IMO.get(n) or ident[n]["imo"]  # noqa: E731
    res = {}

    # ---- A: extended offence-period test
    base = list(csv.DictReader(open(OUT / "offence_period_ships.csv")))
    rows = [[r["ship"], r["anchor"], r["span_start"], float(r["sea_days_inside"]), float(r["sea_days_outside"]),
             int(r["events_inside"]), int(r["events_outside"])] for r in base]
    extra_events = []
    for name, a, p0, p1 in EXTRA:
        anchor = dt.date.fromisoformat(a)
        ids = ar.ids_for(g, name, imo(name), anchor)
        row, evs = offence_row(g, name, ids, anchor, dt.date.fromisoformat(p0), dt.date.fromisoformat(p1))
        print("A", row, evs, flush=True)
        rows.append(row)
        extra_events += evs
    res["A_offence_period_extended"] = summarise(rows)
    res["A_extra_ships"] = [r for r in rows[-len(EXTRA):]]
    res["A_extra_events"] = extra_events

    # ---- B and C: same matched sets
    sets = {}
    for r in csv.DictReader(open(OUT / "audit_sets.csv")):
        sets.setdefault(r["set"], []).append(r)
    B, C, detail = [], [], []
    for name, members in sets.items():
        sb, sc = [], []
        for m in members:
            anchor = dt.date.fromisoformat(m["anchor"])
            ids = ar.ids_for(g, name, imo(name), anchor) if m["role"] == "case" else [m["who"]]
            w0 = dtm(anchor - dt.timedelta(days=WIN)); w90 = dtm(anchor - dt.timedelta(days=90)); w1 = dtm(anchor)
            sea180 = float(m["sea_days"])
            # B: all gaps in the 180-day window
            allg = [x for x in gaps_for(g, ids, w0.date(), anchor, False) if w0 <= P(x["start"]) < w1]
            hrs = sum((P(x["end"]) - P(x["start"])).total_seconds() / 3600 for x in allg if x.get("end"))
            sb.append((m["role"], m["who"], anchor, sea180, len(allg), round(hrs, 1), int(m["loitering_events"])))
            # C: 90-day window
            pv = gp.port_visits(g, ids, w0.date(), anchor)
            sea90 = max(sea_days([(P(v["start"]), P(v["end"])) for v in pv if v.get("end")], w90, w1), 1.0)
            ig = [x for x in gaps_for(g, ids, w0.date(), anchor, True) if w90 <= P(x["start"]) < w1]
            h90 = sum((P(x["end"]) - P(x["start"])).total_seconds() / 3600 for x in ig if x.get("end"))
            sc.append((m["role"], m["who"], anchor, sea90, len(ig), round(h90, 1), 0))
            detail.append([name, m["role"], m["who"], anchor.isoformat(), len(allg), round(hrs, 1),
                           round(sea90, 1), len(ig)])
        B.append(sb)
        C.append(sc)
        print(name, "case all-gaps", sb[0][4], "ctrl", [x[4] for x in sb[1:]], "| 90d case", sc[0][4],
              g.status(), flush=True)
    res["B_all_gaps"] = fl.analyse(B)
    res["C_90_day"] = fl.analyse(C)
    with open(OUT / "robustness_members.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["set", "role", "who", "anchor", "all_gaps_180d", "all_gap_hours_180d", "sea_days_90d",
                    "aisoff_events_90d"])
        w.writerows(detail)
    (OUT / "robustness_results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "A_extra_events"}, indent=1, default=str))
    print(g.status())


if __name__ == "__main__":
    main()
