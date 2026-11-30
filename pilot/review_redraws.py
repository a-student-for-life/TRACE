"""Seed redraws and balance data (REVIEW_ANALYSIS_RULE.md, parts 3 and 4).

Run from the repository root:  python3 -I pilot/review_redraws.py
"""

from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from trace.gfw import GFW  # noqa: E402

_ar = importlib.util.spec_from_file_location("ar", REPO / "pilot" / "audit_rerun.py")
ar = importlib.util.module_from_spec(_ar)
_ar.loader.exec_module(ar)
fl, gp = ar.fl, ar.gp
OUT = REPO / "pilot" / "out"


def coast(lat, lon):
    if lon is None or lat is None:
        return "unknown"
    if lon > 100 or lon < -150 and lat < 30:
        return "Pacific islands" if lon > 100 else "Pacific (Hawaii)"
    if lon < -115:
        return "Pacific"
    if lat < 19 and lon > -68:
        return "Caribbean"
    if lat < 31 and -98 < lon < -81:
        return "Gulf of Mexico"
    return "Atlantic"


def anchor_visit(g, ids, anchor):
    pv = gp.port_visits(g, ids, anchor - dt.timedelta(days=1), anchor + dt.timedelta(days=1))
    for v in pv:
        anc = (v.get("port_visit") or {}).get("intermediateAnchorage") or {}
        if anc.get("flag") in gp.US_FLAGS:
            return anc.get("lat"), anc.get("lon"), (v.get("vessel") or {}).get("flag")
    return None, None, None


def draw(g, name, imo, anchor, exclude, seed):
    ids = ar.ids_for(g, name, imo, anchor)
    case = {"name": name, "imo": imo, "ids": ids, "anchor": anchor, "class": ar.vessel_class(g, ids, anchor)}
    rng = random.Random(seed)
    sea_c, _ = fl.window_measure(g, ids, anchor)
    pool = fl.control_pool(g, case, exclude | set(ids), rng)
    scored = []
    for p in pool:
        sea_p, npv = fl.window_measure(g, [p["id"]], p["anchor"])
        if npv:
            scored.append((abs(math.log(sea_p) - math.log(sea_c)), p, sea_p))
    scored.sort(key=lambda t: t[0])
    ctrls = scored[:10]
    if len(ctrls) < 5:
        return None
    n, h, l = fl.outcomes(g, ids, anchor)
    m = [("case", name, anchor, sea_c, n, h, l)]
    for _, p, sea_p in ctrls:
        n, h, l = fl.outcomes(g, [p["id"]], p["anchor"])
        m.append(("control", p["id"], p["anchor"], sea_p, n, h, l))
    return m


def main():
    g = GFW()
    ident = {r["name"]: r for r in csv.DictReader(open(OUT / "identity_all.csv"))}
    imo = lambda n: ar.FIX_IMO.get(n) or ident[n]["imo"]  # noqa: E731
    sets = {}
    for r in csv.DictReader(open(OUT / "audit_sets.csv")):
        sets.setdefault(r["set"], []).append(r)
    case_ids = set()
    for name, mem in sets.items():
        case_ids |= set(ar.ids_for(g, name, imo(name), dt.date.fromisoformat(mem[0]["anchor"])))

    # ---- balance data for the main sets
    bal = []
    for name, mem in sets.items():
        for m in mem:
            a = dt.date.fromisoformat(m["anchor"])
            ids = ar.ids_for(g, name, imo(name), a) if m["role"] == "case" else [m["who"]]
            lat, lon, flag = anchor_visit(g, ids, a)
            _, npv = fl.window_measure(g, ids, a)
            bal.append([name, m["role"], m["who"], m["anchor"], m["sea_days"], npv, flag or "", coast(lat, lon)])
    with open(OUT / "review_balance.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["set", "role", "who", "anchor", "sea_days", "port_visits_in_window", "flag", "us_coast"])
        w.writerows(bal)
    print("balance done", g.status(), flush=True)

    # ---- seed redraws
    out = []
    for k in (1, 2, 3):
        for name, mem in sets.items():
            a = dt.date.fromisoformat(mem[0]["anchor"])
            s = draw(g, name, imo(name), a, case_ids, f"{fl.SEED}-redraw{k}-{name}")
            if s is None:
                print(k, name, "fewer than five controls", flush=True)
                continue
            for m in s:
                out.append([k, name, m[0], m[1], m[2].isoformat(), round(m[3], 1), m[4], m[5], m[6]])
            print(k, name, [m[4] for m in s], g.status(), flush=True)
        with open(OUT / "review_redraw_sets.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["redraw", "set", "role", "who", "anchor", "sea_days", "aisoff_events", "aisoff_hours",
                        "loitering_events"])
            w.writerows(out)
    print("done", g.status())


if __name__ == "__main__":
    main()
