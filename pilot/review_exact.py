"""Exact conditional inference and leave-one-out (REVIEW_ANALYSIS_RULE.md, parts 1 and 2).

Run from the repository root:  python3 -I pilot/review_exact.py
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy import optimize, stats

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "pilot" / "out"


def conv_pmf(strata, theta):
    """pmf of T = sum of independent Binomial(n_i, p_i(theta)); strata = [(n_i, w_c, w_rest)]."""
    pmf = np.array([1.0])
    for n, wc, wr in strata:
        p = wc * theta / (wc * theta + wr)
        pmf = np.convolve(pmf, stats.binom.pmf(np.arange(n + 1), n, p))
    return pmf


def exact(strata, t_obs):
    tmax = sum(s[0] for s in strata)
    upper_tail = lambda th: conv_pmf(strata, th)[t_obs:].sum()          # P(T >= t)
    lower_tail = lambda th: conv_pmf(strata, th)[: t_obs + 1].sum()     # P(T <= t)
    p = min(1.0, 2 * min(upper_tail(1.0), lower_tail(1.0)))

    def loglik(lt):
        th = math.exp(lt)
        return -sum(stats.binom.logpmf(x, n, wc * th / (wc * th + wr)) for (n, wc, wr), x in zip(strata, xs))
    lo = 0.0 if t_obs == 0 else math.exp(optimize.brentq(lambda lt: upper_tail(math.exp(lt)) - 0.025, -20, 20))
    hi = math.inf if t_obs == tmax else math.exp(optimize.brentq(lambda lt: lower_tail(math.exp(lt)) - 0.025, -20, 20))
    return lo, hi, p


def cmle(strata, xs_):
    global xs
    xs = xs_
    f = lambda lt: -sum(stats.binom.logpmf(x, n, wc * math.exp(lt) / (wc * math.exp(lt) + wr))  # noqa: E731
                        for (n, wc, wr), x in zip(strata, xs))
    r = optimize.minimize_scalar(f, bounds=(-15, 15), method="bounded")
    return math.exp(r.x)


def load_sets(path, key=None):
    sets = {}
    for r in csv.DictReader(open(path)):
        k = (r[key], r["set"]) if key else r["set"]
        sets.setdefault(k, []).append(r)
    return sets


def rate_strata(sets, exclude=()):
    strata, xs_ = [], []
    for k, mem in sets.items():
        name = k[1] if isinstance(k, tuple) else k
        if name in exclude:
            continue
        case = [m for m in mem if m["role"] == "case"][0]
        ctrl = [m for m in mem if m["role"] == "control"]
        n = sum(int(m["aisoff_events"]) for m in mem)
        if n == 0:
            continue
        strata.append((n, float(case["sea_days"]), sum(float(m["sea_days"]) for m in ctrl)))
        xs_.append(int(case["aisoff_events"]))
    return strata, xs_


def binary_strata(sets, exclude=()):
    strata, xs_ = [], []
    for k, mem in sets.items():
        name = k[1] if isinstance(k, tuple) else k
        if name in exclude:
            continue
        pos = [int(m["aisoff_events"]) > 0 for m in mem]
        mcount, N = sum(pos), len(pos)
        if mcount == 0 or mcount == N:
            continue
        case_pos = int([int(m["aisoff_events"]) > 0 for m in mem if m["role"] == "case"][0])
        strata.append((1, mcount, N - mcount))   # one case; P(case positive) = psi*m / (psi*m + N-m)
        xs_.append(case_pos)
    return strata, xs_


def summarise_rate(sets, exclude=()):
    st, x = rate_strata(sets, exclude)
    lo, hi, p = exact(st, sum(x))
    est = cmle(st, x)
    cases = [m for k, mem in sets.items() for m in mem if m["role"] == "case"
             and (k[1] if isinstance(k, tuple) else k) not in exclude]
    ctrls = [m for k, mem in sets.items() for m in mem if m["role"] == "control"
             and (k[1] if isinstance(k, tuple) else k) not in exclude]
    rate = lambda ms: np.mean([30 * int(m["aisoff_events"]) / float(m["sea_days"]) for m in ms])  # noqa: E731
    return {"sets": len(cases), "case_events": sum(x), "strata_with_events": len(st),
            "cond_rate_ratio": round(est, 2), "exact_ci95": [round(lo, 2), round(hi, 2) if hi < 1e6 else None],
            "exact_p": round(p, 3), "mean_rate_cases": round(rate(cases), 4), "mean_rate_controls": round(rate(ctrls), 4),
            "mean_rate_ratio": round(rate(cases) / rate(ctrls), 2),
            "controls_any": f"{sum(int(m['aisoff_events']) > 0 for m in ctrls)}/{len(ctrls)}",
            "cases_any": f"{sum(int(m['aisoff_events']) > 0 for m in cases)}/{len(cases)}"}


def summarise_binary(sets):
    st, x = binary_strata(sets)
    lo, hi, p = exact(st, sum(x))
    return {"cond_odds_ratio": round(cmle(st, x), 2), "exact_ci95": [round(lo, 2), round(hi, 2)], "exact_p": round(p, 3)}


def cp(k, n):
    lo = stats.beta.ppf(0.025, k, n - k + 1) if k else 0.0
    hi = stats.beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return [round(lo, 3), round(hi, 3)]


def offence(t_in, t_out, x_in, n):
    st = [(n, t_in, t_out)]
    lo, hi, p = exact(st, x_in)
    return {"events_inside": x_in, "events_total": n, "rate_ratio": round(cmle(st, [x_in]), 2),
            "exact_ci95": [round(lo, 2), round(hi, 2)], "exact_p": round(p, 3)}


def main():
    sets = load_sets(OUT / "audit_sets.csv")
    res = {"rate_main": summarise_rate(sets), "binary_main": summarise_binary(sets)}
    fe = stats.fisher_exact([[3, 18], [19, 191]])
    ci = stats.contingency.odds_ratio(np.array([[3, 18], [19, 191]]), kind="conditional").confidence_interval()
    res["fisher_pooled"] = {"odds_ratio_conditional": round(float(stats.contingency.odds_ratio(
        np.array([[3, 18], [19, 191]]), kind="conditional").statistic), 2), "ci95": [round(ci.low, 2), round(ci.high, 2)],
        "p": round(fe.pvalue, 3)}
    res["leave_one_out"] = {s: summarise_rate(sets, exclude=(s,)) for s in ("EVRIDIKI", "KRITI RUBY", "GOOD HEART")}
    res["flag_intervals"] = {"sensitivity_3_21": cp(3, 21), "false_positive_19_210": cp(19, 210)}
    o16 = [r for r in csv.DictReader(open(OUT / "offence_period_ships.csv"))]
    ti = sum(float(r["sea_days_inside"]) for r in o16); to = sum(float(r["sea_days_outside"]) for r in o16)
    rob = json.load(open(OUT / "robustness_results.json"))["A_offence_period_extended"]
    res["offence_16"] = offence(ti, to, 3, 8)
    res["offence_18"] = offence(rob["sea_days_inside"], rob["sea_days_outside"], 3, 8)
    ev = [r for r in o16 if r["ship"] != "EVRIDIKI"]
    res["offence_16_without_evridiki"] = offence(sum(float(r["sea_days_inside"]) for r in ev),
                                                 sum(float(r["sea_days_outside"]) for r in ev), 0, 3)
    p = OUT / "review_redraw_sets.csv"
    if p.exists():
        rd = load_sets(p, key="redraw")
        res["redraws"] = {k: summarise_rate({kk: v for kk, v in rd.items() if kk[0] == k})
                          for k in sorted({kk[0] for kk in rd})}
        res["redraws_binary"] = {k: summarise_binary({kk: v for kk, v in rd.items() if kk[0] == k})
                                 for k in sorted({kk[0] for kk in rd})}
    (OUT / "review_exact_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
