"""Figures and derived numbers for the TRACE manuscript, drawn only from files in this repository
and from the cached GFW API responses written by the pilot scripts (no new API calls).

usage: python3 -I paper/make_paper_assets.py <output folder>

The map needs Natural Earth 1:50m land polygons (public domain), which are not committed:
download ne_50m_land.geojson from https://github.com/nvkelso/natural-earth-vector
(geojson/ne_50m_land.geojson) to data/raw/ne/ne_50m_land.geojson.
"""

from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import os
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from trace.gfw import GFW, DATASETS  # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.linewidth": 0.6, "pdf.fonttype": 42})
GREY, BLUE, LIGHT, RED = "#555555", "#1f5fa8", "#b5b5b5", "#b2182b"

sp = importlib.util.spec_from_file_location("fl", REPO / "pilot" / "first_look.py")
fl = importlib.util.module_from_spec(sp)
sp.loader.exec_module(fl)
g = GFW(cache_only=True)


def rows(p):
    return list(csv.DictReader(open(REPO / p)))


# Removed on verification (not an APPS oily-waste conviction); see DEVIATIONS.md, deviation 5.
EXCL = {"NICOS I.V.", "OCEAN PRINCESS", "ALGOMA STRONGFIELD"}
# Main analysis: anchors audited against the court record (ANCHOR_AUDIT_RULE.md, deviation 6).
sets = rows("pilot/out/audit_sets.csv")
audit = {r["ship"]: r for r in rows("pilot/out/anchor_audit.csv")}
ident = {r["name"]: r for r in rows("pilot/out/identity_all.csv")}
frame = {r["name"]: r for r in rows("pilot/all_frame.csv")}
power = json.load(open(REPO / "pilot/out/power_sim_results.json"))
first = json.load(open(REPO / "pilot/out/audit_results.json"))["main"]
audit_sens = json.load(open(REPO / "pilot/out/audit_results.json"))["sensitivity_close_calls"]
first_24 = json.load(open(REPO / "pilot/out/first_look_results_corrected.json"))
first_original = json.load(open(REPO / "pilot/out/first_look_results.json"))
_ar = importlib.util.spec_from_file_location("ar", REPO / "pilot" / "audit_rerun.py")
ar = importlib.util.module_from_spec(_ar)
_ar.loader.exec_module(ar)
cases = []
for r in audit.values():
    if r["decision"] in ("confirmed", "changed"):
        a = dt.date.fromisoformat(r["new_anchor"])
        imo = ar.FIX_IMO.get(r["ship"]) or ident[r["ship"]]["imo"]
        ids = ar.ids_for(g, r["ship"], imo, a)
        cases.append({"name": r["ship"], "imo": imo, "ids": ids, "anchor": a, "class": ar.vessel_class(g, ids, a)})
case_names = [r["who"] for r in sets if r["role"] == "case"]
assert len(case_names) == 21 and len(cases) == 22

# ---------------------------------------------------------------- numbers
FIX_YEARS = {"NILS B": 2014, "LINDAVIA": 2014, "OCEAN HOPE": 2015, "BULK VICTORY": 2012,
             "RIDGEBURY ALEXANDRA Z": None, "LONGSHORE": None, "OCEAN PRINCESS": None}
NOT_FOUND = {"STAR MAIA", "GALLIA GRAECA", "STAVANGER BLOSSOM", "BBC MAGELLAN", "MARGUERITA",
             "ANTONIS G. PAPPADAKIS", "BELLAVIA"}
anchor = {c["name"]: c["anchor"] for c in cases}
cat, year = {}, {}
for name, f in frame.items():
    if name in EXCL:
        continue
    r = ident[name]
    if name in case_names:
        cat[name] = "Analysed"
    elif name in anchor:
        cat[name] = "Excluded (fewer than 5 controls)"
    elif name in NOT_FOUND or name == "JOANNA":
        cat[name] = "Not found in GFW"
    elif name == "LONGSHORE":
        cat[name] = "No U.S. arrival matching the court record"
    else:
        cat[name] = "Identified; window before 2017"
    if name in anchor:
        year[name] = anchor[name].year
    elif name in audit and audit[name]["new_anchor"]:
        year[name] = int(audit[name]["new_anchor"][:4])
    elif name in ("JOANNA", "LONGSHORE"):
        year[name] = {"JOANNA": 2021, "LONGSHORE": 2022}[name]
    elif r.get("us_arrival"):
        year[name] = int(r["us_arrival"][:4])
    elif FIX_YEARS.get(name):
        year[name] = FIX_YEARS[name]
    else:
        year[name] = int(f["approx_detection_date"][:4])
cat["(unnamed, Aquarosa case)"], year["(unnamed, Aquarosa case)"] = "Ship not named", 2015
cat["(unnamed, Kompaniets case)"], year["(unnamed, Kompaniets case)"] = "Ship not named", 2021
counts = Counter(cat.values())
assert sum(counts.values()) == 53 and counts["Analysed"] == 21

case_rows = [r for r in sets if r["role"] == "case"]
ctrl_rows = [r for r in sets if r["role"] == "control"]


def dist(rs):
    c = Counter(min(int(r["aisoff_events"]), 3) for r in rs)
    return [c.get(k, 0) for k in range(4)]


sens = sum(int(r["aisoff_events"]) > 0 for r in case_rows) / len(case_rows)
fpr = sum(int(r["aisoff_events"]) > 0 for r in ctrl_rows) / len(ctrl_rows)
ppv = {p: sens * p / (sens * p + fpr * (1 - p)) for p in (0.01, 0.05, 0.10, 0.20)}
nums = {
    "funnel": dict(counts), "n_cases": len(case_rows), "n_controls": len(ctrl_rows),
    "cases_any": sum(int(r["aisoff_events"]) > 0 for r in case_rows),
    "controls_any": sum(int(r["aisoff_events"]) > 0 for r in ctrl_rows),
    "dist_cases_0_1_2_3plus": dist(case_rows), "dist_controls_0_1_2_3plus": dist(ctrl_rows),
    "sensitivity": round(sens, 4), "false_positive_rate": round(fpr, 4),
    "likelihood_ratio": round(sens / fpr, 2), "ppv": {str(k): round(v, 4) for k, v in ppv.items()},
    "case_sea_days_median": float(np.median([float(r["sea_days"]) for r in case_rows])),
    "control_sea_days_median": float(np.median([float(r["sea_days"]) for r in ctrl_rows])),
    "case_classes": dict(Counter(c["class"] for c in cases if c["name"] in case_names)),
    "anchor_years": dict(Counter(anchor[n].year for n in case_names)),
    "first_look": first, "audit_sensitivity_close_calls": audit_sens, "first_look_24": first_24,
    "first_look_original_27": first_original, "power": power,
}
(OUT / "numbers.json").write_text(json.dumps(nums, indent=1, default=str))

# appendix table of cases
with open(OUT / "cases_table.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name", "imo", "class", "anchor", "date_precision", "sea_days", "aisoff_events", "aisoff_hours",
                "loitering_events", "control_aisoff_events"])
    for c in sorted(cases, key=lambda c: c["anchor"]):
        r = next((x for x in case_rows if x["who"] == c["name"]), None)
        ctrl = [x["aisoff_events"] for x in ctrl_rows if x["set"] == c["name"]]
        prec = {"1": "day", "2": "month", "3": "period"}[audit[c["name"]]["rule_step"]]
        w.writerow([c["name"], c["imo"], c["class"], c["anchor"].isoformat(), prec,
                    r["sea_days"] if r else "", r["aisoff_events"] if r else "", r["aisoff_hours"] if r else "",
                    r["loitering_events"] if r else "", ";".join(ctrl) if r else "excluded"])

# ---------------------------------------------------------------- Figure 1: detections by year
order = ["Analysed", "Excluded (fewer than 5 controls)", "Identified; window before 2017",
         "No U.S. arrival matching the court record", "Not found in GFW", "Ship not named"]
colors = [BLUE, "#7fa7d6", LIGHT, "#c9c9c9", "#e0e0e0", "white"]
yrs = list(range(2012, 2026))
fig, ax = plt.subplots(figsize=(6.3, 3.2))
bottom = np.zeros(len(yrs))
for k, col in zip(order, colors):
    v = np.array([sum(1 for n in cat if cat[n] == k and year[n] == y) for y in yrs])
    ax.bar(yrs, v, bottom=bottom, color=col, edgecolor=GREY, lw=0.5, width=0.75, label=f"{k} ({counts[k]})")
    bottom += v
ax.axvline(2016.5, color=RED, lw=1, ls="--")
ax.text(2016.4, 10.6, "GFW AIS-off events\nstart 1 Jan 2017", color=RED, fontsize=7.5, va="top", ha="right")
ax.set_ylim(0, 11)
ax.set_xticks(yrs)
ax.set_xticklabels([str(y) for y in yrs], fontsize=7.5, rotation=45)
ax.set_ylabel("Convicted ships")
ax.set_xlabel("Year of U.S. detection")
ax.legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.38), ncol=2)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "fig1_timeline.pdf", bbox_inches="tight")
fig.savefig(OUT / "fig1_timeline.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- Figure 2: map
def land(ax):
    gj = json.load(open(REPO / "data/raw/ne/ne_50m_land.geojson"))
    for feat in gj["features"]:
        geom = feat["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in polys:
            xs, ys = zip(*poly[0])
            ax.fill(xs, ys, color="#e6e6e6", lw=0.3, ec="#9a9a9a", zorder=0)


ports, dark = [], []
for c in cases:
    if c["name"] not in case_names:
        continue
    pv = fl.gp.port_visits(g, c["ids"], c["anchor"] - dt.timedelta(days=3), c["anchor"] + dt.timedelta(days=3))
    a = [v for v in pv if v["start"][:10] == c["anchor"].isoformat()
         and ((v.get("port_visit") or {}).get("intermediateAnchorage") or {}).get("flag") in fl.gp.US_FLAGS]
    assert a, c["name"]
    ports.append((a[0]["position"]["lon"], a[0]["position"]["lat"]))
    common = [(f"vessels[{i}]", v) for i, v in enumerate(c["ids"])] + [
        ("start-date", (c["anchor"] - dt.timedelta(days=180)).isoformat()), ("end-date", c["anchor"].isoformat())]
    for e in g.get_all("/events", [("datasets[0]", DATASETS["gaps"]), ("gap-intentional-disabling", "true")] + common):
        if fl.P(e["start"]).date() >= c["anchor"] - dt.timedelta(days=180):
            dark.append((e["position"]["lon"], e["position"]["lat"], c["name"],
                         (fl.P(e["end"]) - fl.P(e["start"])).total_seconds() / 3600))
nums["dark_events"] = dark
(OUT / "numbers.json").write_text(json.dumps(nums, indent=1, default=str))

fig, ax = plt.subplots(figsize=(6.3, 3.3))
land(ax)
ax.scatter(*zip(*ports), s=14, marker="o", facecolor="white", edgecolor=BLUE, lw=0.9, zorder=3,
           label=f"U.S. arrival at detection ({len(case_names)} ships)")
lab = {"EVRIDIKI": "Evridiki", "RIDGEBURY ALEXANDRA Z": "Ridgebury Alexandra Z", "KRITI RUBY": "Kriti Ruby",
       "GOOD HEART": "Good Heart"}
ax.scatter([d[0] for d in dark], [d[1] for d in dark], s=[12 + d[3] / 6 for d in dark], marker="^",
           color=RED, alpha=0.85, zorder=4, label="Start of an AIS-off event (size: hours dark)")
done = set()
for lon, lat, n, h in dark:
    if n in done:
        continue
    done.add(n)
    off = {"EVRIDIKI": (6, -8), "KRITI RUBY": (5, 6), "GOOD HEART": (5, 5)}[n]
    ax.annotate(lab[n], (lon, lat), xytext=off, textcoords="offset points", fontsize=7, color=RED)
ax.set_xlim(-170, 40)
ax.set_ylim(-25, 62)
ax.set_xlabel("Longitude (°)")
ax.set_ylabel("Latitude (°)")
ax.legend(fontsize=7, frameon=True, framealpha=0.9, loc="lower left")
fig.tight_layout()
fig.savefig(OUT / "fig2_map.pdf", bbox_inches="tight")
fig.savefig(OUT / "fig2_map.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- Figure 3: per-set strip plot
by = {}
for r in sets:
    by.setdefault(r["set"], []).append(r)
names = sorted(by, key=lambda n: (float(next(x for x in by[n] if x["role"] == "case")["aisoff_events"]) /
                                  float(next(x for x in by[n] if x["role"] == "case")["sea_days"]),
                                  sum(float(x["aisoff_events"]) for x in by[n])), reverse=True)
fig, ax = plt.subplots(figsize=(6.3, 4.6))
rng = np.random.default_rng(1)
for i, n in enumerate(names):
    for x in by[n]:
        rate = float(x["aisoff_events"]) / float(x["sea_days"]) * 30
        if x["role"] == "case":
            ax.scatter(rate, i, s=26, color=RED, zorder=3, marker="D")
        else:
            ax.scatter(rate, i + rng.uniform(-0.22, 0.22), s=9, color=GREY, alpha=0.55, zorder=2, lw=0)
ax.set_yticks(range(len(names)))
ax.set_yticklabels([n.title().replace("Cma Cgm", "CMA CGM").replace("Ps ", "PS ").replace("Msc", "MSC")
                    .replace("Iii", "III").replace("I.V.", "I.V.") for n in names], fontsize=6.8)
ax.invert_yaxis()
ax.set_xlabel("AIS-off events per 30 days at sea, 180 days before the U.S. arrival")
ax.scatter([], [], s=26, color=RED, marker="D", label="Convicted ship")
ax.scatter([], [], s=9, color=GREY, alpha=0.55, label="Matched control (10 per set)")
ax.legend(fontsize=7, frameon=False, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", color="#eeeeee", lw=0.5)
fig.tight_layout()
fig.savefig(OUT / "fig3_sets.pdf", bbox_inches="tight")
fig.savefig(OUT / "fig3_sets.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- Figure 4: power
P24 = power["power_21_cases"]
rr = [float(k) for k in P24]
fig, ax = plt.subplots(figsize=(4.2, 2.8))
ax.plot(rr, [P24[k]["power_cross_sectional"] for k in P24], "-o", color=BLUE, ms=3.5,
        lw=1, label="Matched comparison (design used)")
fr = first["aisoff_rate"]
ax.axvline(fr["rate_ratio"], color=RED, lw=1, label=f"Observed rate ratio ({fr['rate_ratio']:.1f})")
ax.axhline(0.8, color="#999999", lw=0.6, ls=":")
ax.set_xlabel("True rate ratio of AIS-off events (convicted : ordinary)")
ax.set_ylabel("Power ($\\alpha$ = 0.05)")
ax.set_ylim(0, 1)
ax.legend(fontsize=6.5, frameon=False, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "fig4_power.pdf", bbox_inches="tight")
fig.savefig(OUT / "fig4_power.png", dpi=300, bbox_inches="tight")
plt.close(fig)
print(json.dumps({k: v for k, v in nums.items() if k not in ("first_look", "power", "dark_events")}, indent=1,
                 default=str))
