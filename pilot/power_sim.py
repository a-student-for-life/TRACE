"""TRACE power simulation using control-type ships only (no convicted ship's outcomes).

Run from the repository root:  python3 -I pilot/power_sim.py

1. Sample ordinary foreign-flag cargo ships and tankers that made a port visit in the US EEZ: one
   week per quarter, 2018 Q1 to 2024 Q2, up to 10 ships per week. A ship's first US port visit
   in that week is its anchor date.
2. For each sampled ship, pull its GFW intentional AIS-off events and port visits from 365 days
   before to 365 days after the anchor. Compute AIS-off events per 30 days at sea in the "pre"
   year and the "post" year.
3. Simulate two designs with 26 "cases" (24 with a post year) and 10 controls each, drawing every
   case and control from the real sampled ships:
   A. Cross-sectional (the original plan): rank of the case's pre-year rate among its controls'.
   B. Before/after (paired): rank of the case's change (pre minus post) among its controls'
      changes. Controls give the change expected without any offence.
   Effect model: during the offence (pre) year a case's AIS-off rate is multiplied by a rate ratio
   RR (extra events ~ Poisson((RR - 1) x shrunk rate x days at sea)). After detection it behaves
   like an ordinary ship (its real post-year counts).
   Each simulated study is tested with a within-set permutation test (two-sided, alpha 0.05).

Writes pilot/out/power_sim_ships.csv and pilot/out/power_sim_results.json.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import random
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from trace.gfw import GFW, DATASETS  # noqa: E402

OUT = REPO / "pilot" / "out"
US_EEZ = 8456
SEED = 20261115
PER_WEEK = 10


def quarters():
    d = dt.date(2018, 1, 8)
    while d <= dt.date(2024, 4, 8):
        yield d
        m = d.month + 3
        d = dt.date(d.year + (m > 12), (m - 1) % 12 + 1, 8)


def sample_ships(g: GFW, rng: random.Random) -> list[dict]:
    ships, seen = [], set()
    for q in quarters():
        for vtype in ["CARGO", "OTHER"]:
            body = g.post("/events", [("limit", "100"), ("offset", "0")], {
                "datasets": [DATASETS["port_visits"]],
                "startDate": q.isoformat(), "endDate": (q + dt.timedelta(days=7)).isoformat(),
                "region": {"dataset": "public-eez-areas", "id": US_EEZ},
                "confidences": ["4"], "vesselTypes": [vtype]})
            ev = [e for e in body.get("entries", [])
                  if (e.get("vessel") or {}).get("flag") not in (None, "USA")
                  and ((e.get("port_visit") or {}).get("intermediateAnchorage") or {}).get("flag") == "USA"]
            rng.shuffle(ev)
            k = PER_WEEK // 2
            for e in ev:
                vid = e["vessel"]["id"]
                if vid in seen:
                    continue
                seen.add(vid)
                ships.append({"vessel_id": vid, "type": e["vessel"].get("type"),
                              "flag": e["vessel"].get("flag"), "anchor": e["start"][:10]})
                k -= 1
                if k == 0:
                    break
    return ships


def days_in_port(pv: list[dict], w0: dt.datetime, w1: dt.datetime) -> float:
    iv = sorted((max(dt.datetime.fromisoformat(v["start"].replace("Z", "+00:00")), w0),
                 min(dt.datetime.fromisoformat(v["end"].replace("Z", "+00:00")), w1)) for v in pv)
    tot, cs, ce = dt.timedelta(0), None, None
    for a, b in iv:
        if b <= a:
            continue
        if ce is None or a > ce:
            if ce is not None:
                tot += ce - cs
            cs, ce = a, b
        else:
            ce = max(ce, b)
    if ce is not None:
        tot += ce - cs
    return tot.total_seconds() / 86400


def measure(g: GFW, ship: dict) -> dict:
    a = dt.datetime.fromisoformat(ship["anchor"]).replace(tzinfo=dt.timezone.utc)
    s, e = a - dt.timedelta(days=365), a + dt.timedelta(days=365)
    common = [("vessels[0]", ship["vessel_id"]), ("start-date", s.date().isoformat()),
              ("end-date", e.date().isoformat())]
    gaps = g.get_all("/events", [("datasets[0]", DATASETS["gaps"]),
                                 ("gap-intentional-disabling", "true")] + common)
    pv = g.get_all("/events", [("datasets[0]", DATASETS["port_visits"]),
                               ("confidences[0]", "3"), ("confidences[1]", "4")] + common)
    out = dict(ship)
    for label, w0, w1 in [("pre", s, a), ("post", a, e)]:
        n = sum(1 for x in gaps if w0 <= dt.datetime.fromisoformat(x["start"].replace("Z", "+00:00")) < w1)
        sea = 365 - days_in_port(pv, w0, w1)
        out[f"{label}_events"], out[f"{label}_sea_days"] = n, round(sea, 1)
        out[f"{label}_has_ais"] = int(any(w0 <= dt.datetime.fromisoformat(x["start"].replace("Z", "+00:00")) < w1 for x in pv))
    return out


def simulate(ships: list[dict], rr_list, n_cases=26, n_paired=24, n_ctrl=10, reps=1000, perms=400,
             seed=SEED) -> dict:
    rng = np.random.default_rng(seed)
    pre_e = np.array([s["pre_events"] for s in ships], float)
    pre_d = np.array([max(s["pre_sea_days"], 30.0) for s in ships])
    post_e = np.array([s["post_events"] for s in ships], float)
    post_d = np.array([max(s["post_sea_days"], 30.0) for s in ships])
    # gamma prior for per-ship rates (method of moments), used to shrink rates of zero-event ships
    r = pre_e / pre_d
    m, v = r.mean(), r.var()
    beta = m / max(v - m / pre_d.mean(), 1e-9)
    alpha = m * beta
    lam = (pre_e + alpha) / (pre_d + beta)
    N = len(ships)
    res = {}
    for rr in rr_list:
        hitA = hitB = 0
        aucA = []
        for _ in range(reps):
            idx = rng.choice(N, size=(n_cases, n_ctrl + 1), replace=False if N >= n_cases * (n_ctrl + 1) else True)
            c = idx[:, 0]
            extra = rng.poisson((rr - 1) * lam[c] * pre_d[c])
            pre_rate = (pre_e[idx] / pre_d[idx]) * 30
            pre_rate[:, 0] = (pre_e[c] + extra) / pre_d[c] * 30
            post_rate = (post_e[idx] / post_d[idx]) * 30
            # A: cross-sectional on pre-year rate
            statA = within_set_auc(pre_rate)
            # B: paired change, first n_paired sets only
            chg = (pre_rate - post_rate)[:n_paired]
            statB = within_set_auc(chg)
            pA = perm_p(pre_rate, statA, perms, rng)
            pB = perm_p(chg, statB, perms, rng)
            hitA += pA < 0.05
            hitB += pB < 0.05
            aucA.append(statA)
        res[str(rr)] = {"power_cross_sectional": round(hitA / reps, 3),
                        "power_before_after": round(hitB / reps, 3),
                        "mean_auc_cross_sectional": round(float(np.mean(aucA)), 3)}
        print(rr, res[str(rr)], flush=True)
    return res


def within_set_auc(x: np.ndarray) -> float:
    """Mean over sets of the case's (column 0) rank among its set, scaled 0-1, ties averaged."""
    case = x[:, :1]
    ctrl = x[:, 1:]
    return float(np.mean(((ctrl < case).sum(1) + 0.5 * (ctrl == case).sum(1)) / ctrl.shape[1]))


def perm_p(x: np.ndarray, obs: float, perms: int, rng) -> float:
    k = x.shape[1]
    null = np.empty(perms)
    rows = np.arange(x.shape[0])[:, None]
    for i in range(perms):
        j = rng.integers(0, k, size=x.shape[0])           # which member is the "case" in each set
        # swap: put member j first, the original case into j's slot
        y = x.copy()
        y[rows[:, 0], 0], y[rows[:, 0], j] = x[rows[:, 0], j], x[rows[:, 0], 0]
        null[i] = within_set_auc(y)
    return float((np.sum(np.abs(null - 0.5) >= abs(obs - 0.5)) + 1) / (perms + 1))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    g = GFW()
    rng = random.Random(SEED)
    sample = sample_ships(g, rng)
    print(f"sampled {len(sample)} ships; {g.status()}", flush=True)
    rows = []
    for i, s in enumerate(sample):
        rows.append(measure(g, s))
        if (i + 1) % 50 == 0:
            print(f"measured {i + 1}; {g.status()}", flush=True)
    with open(OUT / "power_sim_ships.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    usable = [r for r in rows if r["pre_has_ais"] and r["post_has_ais"]]
    pre = np.array([r["pre_events"] for r in usable])
    post = np.array([r["post_events"] for r in usable])
    desc = {"ships_sampled": len(rows), "ships_usable": len(usable),
            "share_zero_pre": round(float(np.mean(pre == 0)), 3),
            "mean_pre_events": round(float(pre.mean()), 2), "mean_post_events": round(float(post.mean()), 2),
            "pre_post_spearman": round(float(np.corrcoef(np.argsort(np.argsort(pre)), np.argsort(np.argsort(post)))[0, 1]), 3)}
    print(desc, flush=True)
    res = simulate(usable, [1.0, 1.5, 2.0, 3.0, 5.0])
    (OUT / "power_sim_results.json").write_text(json.dumps({"descriptives": desc, "power": res}, indent=1))
    print(g.status())


if __name__ == "__main__":
    main()
