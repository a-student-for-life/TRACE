"""TRACE first look, implementing FIRST_LOOK_PLAN.md (committed before this script was run).

Run from the repository root:  python3 -I pilot/first_look.py
Writes pilot/out/first_look_sets.csv and pilot/out/first_look_results.json.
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

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from trace.gfw import GFW, DATASETS  # noqa: E402


def _load(name):
    sp = importlib.util.spec_from_file_location(name, REPO / "pilot" / f"{name}.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


gp, ia = _load("gfw_pilot"), _load("identity_all")
SEED = 20261115
US_EEZ = 8456
WIN = 180
AIS_OFF_START = dt.date(2017, 1, 1)
FIXES = {  # name -> (IMO, approximate date, precision)
    "RIDGEBURY ALEXANDRA Z": ("9439785", "2018-03-01", "year"),
    "LONGSHORE": ("9450806", "2022-02-22", "month"),
    "OCEAN PRINCESS": ("9245196", "2018-01-01", "year"),
    "NAVE CIELO": ("9301976", "2017-12-15", "month"),
}


def P(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


def ids_for_imo(g, imo):
    b = g.get("/vessels/search", [("query", imo), ("datasets[0]", DATASETS["identity"]), ("limit", "10")])
    out = set()
    for e in b.get("entries", []):
        if any(s.get("imo") == imo for s in e.get("selfReportedInfo") or []) or \
                any(r.get("imo") == imo for r in e.get("registryInfo") or []):
            out.update(s.get("id") for s in e.get("selfReportedInfo") or [])
    return sorted(out)


def build_cases(g):
    frame = {r["name"]: r for r in csv.DictReader(open(REPO / "pilot" / "all_frame.csv"))}
    ident = {r["name"]: r for r in csv.DictReader(open(REPO / "pilot" / "out" / "identity_all.csv"))}
    cases = []
    for name, r in ident.items():
        if name in FIXES:
            imo, approx, prec = FIXES[name]
            ids = ids_for_imo(g, imo)
        elif r["status"] == "resolved":
            imo, approx, prec = r["imo"], frame[name]["approx_detection_date"], frame[name]["date_precision"]
            a = dt.datetime.fromisoformat(approx).replace(tzinfo=dt.timezone.utc)
            grp = [c for c in ia.candidates(g, name, a) if (c["imo"] or "") == imo] or \
                  [c for c in ia.candidates(g, name, a)]
            ids = grp[0]["vessel_ids"] if grp else []
        else:
            continue
        a = dt.datetime.fromisoformat(approx).replace(tzinfo=dt.timezone.utc)
        cov = gp.coverage(g, {"vessel_ids": ids}, a, prec)
        if not cov.get("us_arrival"):
            continue
        anchor = dt.date.fromisoformat(cov["us_arrival"])
        if anchor - dt.timedelta(days=WIN) < AIS_OFF_START:
            continue
        # vessel class as GFW labels it in events
        pv = gp.port_visits(g, ids, anchor - dt.timedelta(days=3), anchor + dt.timedelta(days=3))
        vclass = next((v["vessel"].get("type") for v in pv if v.get("vessel")), None)
        cases.append({"name": name, "imo": imo, "ids": ids, "anchor": anchor, "class": vclass})
    return cases


def window_measure(g, ids, anchor: dt.date):
    w0 = dt.datetime.combine(anchor - dt.timedelta(days=WIN), dt.time(), dt.timezone.utc)
    w1 = dt.datetime.combine(anchor, dt.time(), dt.timezone.utc)
    pv = gp.port_visits(g, ids, w0.date(), anchor)
    iv = sorted((max(P(v["start"]), w0), min(P(v["end"]), w1)) for v in pv)
    tot, cs, ce = 0.0, None, None
    for a, b in iv:
        if b <= a:
            continue
        if ce is None or a > ce:
            if ce is not None:
                tot += (ce - cs).total_seconds()
            cs, ce = a, b
        else:
            ce = max(ce, b)
    if ce is not None:
        tot += (ce - cs).total_seconds()
    return max(WIN - tot / 86400, 1.0), len(pv)


def outcomes(g, ids, anchor):
    common = [(f"vessels[{i}]", v) for i, v in enumerate(ids)] + [
        ("start-date", (anchor - dt.timedelta(days=WIN)).isoformat()), ("end-date", anchor.isoformat())]
    gaps = g.get_all("/events", [("datasets[0]", DATASETS["gaps"]), ("gap-intentional-disabling", "true")] + common)
    loit = g.get_all("/events", [("datasets[0]", DATASETS["loitering"])] + common)
    w0 = dt.datetime.combine(anchor - dt.timedelta(days=WIN), dt.time(), dt.timezone.utc)
    gaps = [x for x in gaps if P(x["start"]) >= w0]
    loit = [x for x in loit if P(x["start"]) >= w0]
    hours = sum((P(x["end"]) - P(x["start"])).total_seconds() / 3600 for x in gaps if x.get("end"))
    return len(gaps), round(hours, 1), len(loit)


def control_pool(g, case, case_ids_all, rng):
    a = case["anchor"]
    body0 = g.post("/events", [("limit", "1"), ("offset", "0")], {
        "datasets": [DATASETS["port_visits"]], "startDate": (a - dt.timedelta(days=15)).isoformat(),
        "endDate": (a + dt.timedelta(days=15)).isoformat(),
        "region": {"dataset": "public-eez-areas", "id": US_EEZ}, "confidences": ["4"]})
    total = body0.get("total") or 0
    pool, seen = [], set()
    offsets = sorted(rng.sample(range(0, max(total - 100, 1), 100), k=min(8, max(total // 100, 1))))
    for off in offsets:
        b = g.post("/events", [("limit", "100"), ("offset", str(off))], {
            "datasets": [DATASETS["port_visits"]], "startDate": (a - dt.timedelta(days=15)).isoformat(),
            "endDate": (a + dt.timedelta(days=15)).isoformat(),
            "region": {"dataset": "public-eez-areas", "id": US_EEZ}, "confidences": ["4"]})
        for e in b.get("entries", []):
            v = e.get("vessel") or {}
            anc = ((e.get("port_visit") or {}).get("intermediateAnchorage") or {})
            if v.get("type") != case["class"] or v.get("flag") in (None, "USA") or anc.get("flag") != "USA":
                continue
            if v["id"] in seen or v["id"] in case_ids_all:
                continue
            seen.add(v["id"])
            pool.append({"id": v["id"], "anchor": P(e["start"]).date()})
        if len(pool) >= 60:
            break
    rng.shuffle(pool)
    return pool[:40]


def set_auc(x):
    case, ctrl = x[0], np.array(x[1:])
    return float(((ctrl < case).sum() + 0.5 * (ctrl == case).sum()) / len(ctrl))


def main():
    g = GFW()
    rng = random.Random(SEED)
    cases = build_cases(g)
    print(f"{len(cases)} cases included; {g.status()}", flush=True)
    all_ids = {i for c in cases for i in c["ids"]}
    sets, rows = [], []
    for c in cases:
        sea_c, _ = window_measure(g, c["ids"], c["anchor"])
        pool = control_pool(g, c, all_ids, rng)
        scored = []
        for p in pool:
            sea_p, npv = window_measure(g, [p["id"]], p["anchor"])
            if npv == 0:
                continue
            scored.append((abs(math.log(sea_p) - math.log(sea_c)), p, sea_p))
        scored.sort(key=lambda t: t[0])
        ctrls = scored[:10]
        if len(ctrls) < 5:
            print(f"{c['name']}: only {len(ctrls)} controls, dropped", flush=True)
            continue
        # outcomes are pulled only now, after the set is fixed
        n_c, h_c, l_c = outcomes(g, c["ids"], c["anchor"])
        members = [("case", c["name"], c["anchor"], sea_c, n_c, h_c, l_c)]
        for _, p, sea_p in ctrls:
            n, h, l = outcomes(g, [p["id"]], p["anchor"])
            members.append(("control", p["id"], p["anchor"], sea_p, n, h, l))
        sets.append(members)
        for m in members:
            rows.append({"set": c["name"], "role": m[0], "who": m[1], "anchor": m[2].isoformat(),
                         "sea_days": round(m[3], 1), "aisoff_events": m[4], "aisoff_hours": m[5],
                         "loitering_events": m[6]})
        print(f"{c['name']:<22} class={c['class']:<18} sea={sea_c:6.1f} aisoff={n_c} hours={h_c} "
              f"loiter={l_c} | controls aisoff={[m[4] for m in members[1:]]}  {g.status()}", flush=True)
    with open(REPO / "pilot" / "out" / "first_look_sets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    res = analyse(sets)
    (REPO / "pilot" / "out" / "first_look_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    print(g.status())


def analyse(sets):
    nprng = np.random.default_rng(SEED)
    out = {"n_sets": len(sets), "n_controls": sum(len(s) - 1 for s in sets)}
    for key, idx in [("aisoff_rate", 4), ("aisoff_hours_share", 5), ("loitering_rate", 6)]:
        def val(m):
            if key == "aisoff_hours_share":
                return m[5] / (m[3] * 24)
            return m[idx] / m[3] * 30
        X = [[val(m) for m in s] for s in sets]
        auc = float(np.mean([set_auc(x) for x in X]))
        # within-set permutation
        null = np.empty(10000)
        for i in range(10000):
            tot = 0.0
            for x in X:
                j = nprng.integers(0, len(x))
                y = list(x)
                y[0], y[j] = y[j], y[0]
                tot += set_auc(y)
            null[i] = tot / len(X)
        p = float((np.sum(np.abs(null - 0.5) >= abs(auc - 0.5)) + 1) / 10001)
        case_m = np.array([x[0] for x in X])
        ctrl_m = np.array([np.mean(x[1:]) for x in X])
        rr = float(case_m.mean() / ctrl_m.mean()) if ctrl_m.mean() > 0 else float("inf")
        boots = []
        for _ in range(2000):
            b = nprng.integers(0, len(X), len(X))
            cm, km = case_m[b].mean(), ctrl_m[b].mean()
            boots.append(cm / km if km > 0 else np.nan)
        boots = np.array(boots)
        boots = boots[np.isfinite(boots)]
        lo, hi = (float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))) if len(boots) else (None, None)
        any_case = float(np.mean([x[0] > 0 for x in X]))
        any_ctrl = float(np.mean([v > 0 for x in X for v in x[1:]]))
        out[key] = {"auc": round(auc, 3), "perm_p_two_sided": round(p, 4),
                    "rate_ratio": round(rr, 2), "rate_ratio_ci95": [round(lo, 2) if lo is not None else None,
                                                                    round(hi, 2) if hi is not None else None],
                    "share_cases_any": round(any_case, 3), "share_controls_any": round(any_ctrl, 3),
                    "case_mean": round(float(case_m.mean()), 4), "control_mean": round(float(ctrl_m.mean()), 4)}
    return out


if __name__ == "__main__":
    main()
