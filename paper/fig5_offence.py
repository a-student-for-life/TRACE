"""Figure 5: discharge periods and AIS-off events in the year before arrival (cached results only).

Run from the repository root:  python3 paper/fig5_offence.py <outdir>
"""

import csv
import datetime as dt
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "paper" / "figures"
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.linewidth": 0.6, "pdf.fonttype": 42})
GREY, BLUE, LIGHT, RED = "#555555", "#1f5fa8", "#b5b5b5", "#b2182b"

D = REPO / "pilot" / "out"
ships = list(csv.DictReader(open(D / "offence_period_ships.csv")))
events = list(csv.DictReader(open(D / "offence_period_events.csv")))
rob = json.load(open(D / "robustness_results.json"))
periods = {r["ship"]: r for r in csv.DictReader(open(D / "offence_periods.csv"))}
rows = [(r["ship"], dt.date.fromisoformat(r["anchor"]), dt.date.fromisoformat(r["span_start"]),
         dt.date.fromisoformat(r["offence_start_clipped"]),
         dt.date.fromisoformat(r["offence_end_clipped"]) if r["offence_end_clipped"] else None) for r in ships]
for x in rob["A_extra_ships"]:
    a = dt.date.fromisoformat(x[1])
    extra = {"SEA FAITH": ("2017-03-10", "2017-03-18"), "LONGSHORE": ("2021-10-01", "2021-12-31")}[x[0]]
    rows.append((x[0], a, dt.date.fromisoformat(x[2]), dt.date.fromisoformat(extra[0]),
                 min(dt.date.fromisoformat(extra[1]), a - dt.timedelta(days=1))))
rows.sort(key=lambda r: r[1])
ev = {}
for e in events:
    ev.setdefault(e["ship"], []).append((int(e["days_before_anchor"]), float(e["hours"]) if e["hours"] else 12.0,
                                         e["inside_offence_period"] == "inside"))
for e in rob["A_extra_events"]:
    ev.setdefault(e[0], []).append((e[3], 12.0, e[2] == "inside"))

def nm(n):
    return (n.title().replace("Cma Cgm", "CMA CGM").replace("Ps ", "PS ").replace("Msc", "MSC")
            .replace("Iii", "III"))

fig, ax = plt.subplots(figsize=(6.6, 5.0))
for i, (name, a, s0, o0, o1) in enumerate(rows):
    y = len(rows) - 1 - i
    span0 = (a - s0).days
    ax.barh(y, span0, left=-span0, height=0.55, color="#ececec", edgecolor="none")
    if span0 < 365:
        ax.barh(y, 365 - span0, left=-365, height=0.55, color="white", edgecolor=LIGHT, hatch="////", lw=0)
    end = o1 if o1 else o0
    left = -(a - o0).days
    width = max((end - o0).days + 1, 2)
    ax.barh(y, width, left=left, height=0.55, color=BLUE, alpha=0.75, edgecolor="none")
    for d, h, inside in ev.get(name, []):
        ax.scatter(-d, y, marker="v", s=18 + h * 0.6, color=RED, edgecolor="white", lw=0.4, zorder=3)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([nm(r[0]) + f" ({r[1].year})" for r in reversed(rows)], fontsize=7)
ax.set_xlim(-368, 4)
ax.set_ylim(-0.7, len(rows) - 0.3)
ax.axvline(0, color=GREY, lw=0.6)
ax.set_xlabel("Days before the U.S. arrival at which the ship was caught")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.legend(handles=[Patch(color=BLUE, alpha=0.75, label="Discharge period stated in court record"),
                   Patch(facecolor="#ececec", label="Year before arrival"),
                   Patch(facecolor="white", edgecolor=LIGHT, hatch="////", label="Before 2017 (no AIS-off data)"),
                   Line2D([], [], marker="v", ls="", color=RED, label="AIS-off event (size: hours dark)")],
          fontsize=6.8, frameon=False, loc="upper center", bbox_to_anchor=(0.42, -0.12), ncol=2)
fig.savefig(OUT / "fig5_offence.pdf", bbox_inches="tight")
fig.savefig(OUT / "fig5_offence.png", dpi=200, bbox_inches="tight")
print(len(rows), "ships")
