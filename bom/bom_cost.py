#!/usr/bin/env python3
"""Roll up bom/*.csv into pilot and production cost estimates.

Usage: python3 bom/bom_cost.py [--pilot-tags 25] [--spares 0.10] [--set 100]

Stdlib only. Edit the CSVs, rerun, and paste the output into docs/cost.md.
"""
import argparse
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    with open(HERE / name, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot-tags", type=int, default=25)
    ap.add_argument("--spares", type=float, default=0.10)
    ap.add_argument("--set", type=int, default=100)
    a = ap.parse_args()

    parts = load("parts.csv")
    fixed = load("fixed_costs.csv")
    extras = load("prod_extras.csv")

    build = math.ceil(a.pilot_tags * (1 + a.spares))
    pilot_tag = sum(float(p["qty_per_tag"]) * float(p["pilot_usd_each"]) for p in parts)
    prod_parts = sum(float(p["qty_per_tag"]) * float(p["prod_usd_each"]) for p in parts)
    prod_extra = sum(float(e["usd_per_tag"]) for e in extras)
    pilot_fixed = sum(float(f["usd"]) for f in fixed if f["scenario"] == "pilot")
    prod_once = sum(float(f["usd"]) for f in fixed if f["scenario"] == "production")
    guessed = sum(float(p["qty_per_tag"]) * float(p["pilot_usd_each"])
                  for p in parts if p["pilot_basis"] != "quoted")

    print(f"## Pilot: {a.pilot_tags} tags (+{a.spares:.0%} spares = {build} sets)\n")
    print("| id | function | qty | $ each | $ per tag | basis |")
    print("|---|---|---|---|---|---|")
    for p in parts:
        q, u = float(p["qty_per_tag"]), float(p["pilot_usd_each"])
        print(f"| {p['id']} | {p['function']} | {q:g} | {u:.2f} | {q*u:.2f} | {p['pilot_basis']} |")
    print(f"\nParts per tag: **${pilot_tag:.2f}** (of which ${guessed:.2f} is guessed)")
    print(f"Parts for {build} sets: ${pilot_tag*build:,.0f}")
    print(f"Boards, stencil, shipping, spares: ${pilot_fixed:,.0f}")
    total = pilot_tag * build + pilot_fixed
    print(f"**Pilot total: ${total:,.0f}** (≈ ${total/a.pilot_tags:.2f} per working tag)\n")

    per = prod_parts + prod_extra
    print(f"## Production: set of {a.set} tags, parts priced at 1k+ volume\n")
    print(f"Parts ${prod_parts:.2f} + PCB/assembly/enclosure ${prod_extra:.2f} = **${per:.2f} per tag**")
    print(f"**Set of {a.set}: ${per*a.set:,.0f}**")
    print(f"One-time (tooling + certification): ${prod_once:,.0f}")


if __name__ == "__main__":
    main()
