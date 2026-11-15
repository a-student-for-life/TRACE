"""TRACE audited comparison, implementing ANCHOR_AUDIT_RULE.md (committed before this script ran).

Ships whose anchor is confirmed keep their matched set from pilot/out/first_look_sets.csv.
Ships whose anchor changed get a new set, drawn by the unchanged procedure in first_look.py with
a generator seeded from the study seed and the ship's name. Outcomes for a new set are pulled
only after the set is fixed. Run from the repository root:  python3 -I pilot/audit_rerun.py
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

_sp = importlib.util.spec_from_file_location("first_look", REPO / "pilot" / "first_look.py")
fl = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(fl)
gp, ia = fl.gp, fl.ia

OUT = REPO / "pilot" / "out"
FIX_IMO = {"RIDGEBURY ALEXANDRA Z": "9439785", "LONGSHORE": "9450806", "NAVE CIELO": "9301976"}
SENS_ANCHOR = {"KOTA HARUM": "2019-10-21", "MSC SAMIRA III": "2025-01-26", "LONGSHORE": "2022-02-22"}


def ids_for(g, name, imo, anchor):
    if name in FIX_IMO:
        return fl.ids_for_imo(g, FIX_IMO[name])
    a = dt.datetime.combine(anchor, dt.time(), dt.timezone.utc)
    grp = [c for c in ia.candidates(g, name, a) if (c["imo"] or "") == imo]
    return grp[0]["vessel_ids"] if grp else fl.ids_for_imo(g, imo)


def vessel_class(g, ids, anchor):
    pv = gp.port_visits(g, ids, anchor - dt.timedelta(days=3), anchor + dt.timedelta(days=3))
    return next((v["vessel"].get("type") for v in pv if v.get("vessel")), None)


def old_sets():
    rows = list(csv.DictReader(open(OUT / "first_look_sets.csv")))
    sets = {}
    for r in rows:
        m = (r["role"], r["who"], dt.date.fromisoformat(r["anchor"]), float(r["sea_days"]),
             int(r["aisoff_events"]), float(r["aisoff_hours"]), int(r["loitering_events"]))
        sets.setdefault(r["set"], []).append(m)
    return sets


def new_set(g, name, imo, anchor, exclude_ids):
    ids = ids_for(g, name, imo, anchor)
    case = {"name": name, "imo": imo, "ids": ids, "anchor": anchor, "class": vessel_class(g, ids, anchor)}
    rng = random.Random(f"{fl.SEED}-{name}")
    sea_c, _ = fl.window_measure(g, ids, anchor)
    pool = fl.control_pool(g, case, exclude_ids | set(ids), rng)
    scored = []
    for p in pool:
        sea_p, npv = fl.window_measure(g, [p["id"]], p["anchor"])
        if npv == 0:
            continue
        scored.append((abs(math.log(sea_p) - math.log(sea_c)), p, sea_p))
    scored.sort(key=lambda t: t[0])
    ctrls = scored[:10]
    if len(ctrls) < 5:
        print(f"{name}: only {len(ctrls)} controls, dropped", flush=True)
        return None, case
    # outcomes are pulled only now, after the set is fixed
    n_c, h_c, l_c = fl.outcomes(g, ids, anchor)
    members = [("case", name, anchor, sea_c, n_c, h_c, l_c)]
    for _, p, sea_p in ctrls:
        n, h, l = fl.outcomes(g, [p["id"]], p["anchor"])
        members.append(("control", p["id"], p["anchor"], sea_p, n, h, l))
    print(f"{name:<22} {anchor} class={case['class']} sea={sea_c:.1f} aisoff={n_c} hours={h_c} "
          f"| controls={[m[4] for m in members[1:]]}  {g.status()}", flush=True)
    return members, case


def write_sets(path, sets):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["set", "role", "who", "anchor", "sea_days", "aisoff_events", "aisoff_hours", "loitering_events"])
        for s in sets:
            for m in s:
                w.writerow([s[0][1], m[0], m[1], m[2].isoformat(), round(m[3], 1), m[4], m[5], m[6]])


def main():
    g = GFW()
    audit = list(csv.DictReader(open(OUT / "anchor_audit.csv")))
    ident = {r["name"]: r for r in csv.DictReader(open(REPO / "pilot" / "out" / "identity_all.csv"))}
    old = old_sets()
    imo = lambda n: FIX_IMO.get(n) or ident[n]["imo"]  # noqa: E731
    keep = [r for r in audit if r["decision"] in ("confirmed", "changed")]
    # exclude every analysed convicted ship from every control pool
    case_ids = set()
    for r in keep:
        case_ids |= set(ids_for(g, r["ship"], imo(r["ship"]), dt.date.fromisoformat(r["new_anchor"])))

    main_sets, log = [], []
    for r in keep:
        name, anchor = r["ship"], dt.date.fromisoformat(r["new_anchor"])
        if r["decision"] == "confirmed":
            if name in old:
                main_sets.append(old[name])
                log.append((name, "kept existing set"))
            else:
                log.append((name, "confirmed but had no set (fewer than five controls); excluded"))
            continue
        s, _ = new_set(g, name, imo(name), anchor, case_ids)
        if s:
            main_sets.append(s)
            log.append((name, f"new set at {anchor}"))
        else:
            log.append((name, f"new anchor {anchor}: fewer than five controls; excluded"))

    write_sets(OUT / "audit_sets.csv", main_sets)
    res = {"main": fl.analyse(main_sets)}

    # pre-specified sensitivity: alternative choices where the rule is close
    sens = [s for s in main_sets if s[0][1] not in SENS_ANCHOR]
    for name, a in SENS_ANCHOR.items():
        anchor = dt.date.fromisoformat(a)
        if name in old and old[name][0][2] == anchor:
            sens.append(old[name])
        else:
            s, _ = new_set(g, name, imo(name), anchor, case_ids)
            if s:
                sens.append(s)
    res["sensitivity_close_calls"] = fl.analyse(sens)
    res["log"] = log
    (OUT / "audit_results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "log"}, indent=1))
    print(g.status())


if __name__ == "__main__":
    main()
