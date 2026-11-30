"""Arrival-coast sensitivity check (COAST_SENSITIVITY_RULE.md).

Run from the repository root:  python3 -I pilot/coast_sensitivity.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "pilot" / "out"
sys.path.insert(0, str(REPO / "pilot"))

import review_exact as rx  # noqa: E402


def group(label: str) -> str:
    return "Pacific" if label.startswith("Pacific") else label


def main():
    coast = {}
    for r in csv.DictReader(open(OUT / "review_balance.csv")):
        coast[(r["set"], r["who"])] = group(r["us_coast"])
    sets = rx.load_sets(OUT / "audit_sets.csv")
    kept, dropped = {}, []
    for name, mem in sets.items():
        case = [m for m in mem if m["role"] == "case"][0]
        cc = coast[(name, case["who"])]
        ctrls = [m for m in mem if m["role"] == "control" and coast[(name, m["who"])] == cc]
        if not ctrls:
            dropped.append({"set": name, "coast": cc, "case_events": int(case["aisoff_events"])})
            continue
        kept[name] = [case] + ctrls
    res = {
        "sets_kept": len(kept),
        "controls_kept": sum(len(m) - 1 for m in kept.values()),
        "dropped": dropped,
        "binary": rx.summarise_binary(kept),
        "rate": rx.summarise_rate(kept),
    }
    (OUT / "coast_sensitivity_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
