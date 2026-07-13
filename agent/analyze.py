#!/usr/bin/env python3
"""Compute pattern aggregates from data/results.json for the case-study page.

Run:  python3 agent/analyze.py   -> writes data/analysis.json and prints a digest
"""
import json
import pathlib
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = json.loads((ROOT / "data" / "results.json").read_text())
OUT = ROOT / "data" / "analysis.json"


def main():
    auth = Counter()
    auth_combo = Counter()
    access = Counter()
    verdict = Counter()
    mcp = Counter()
    api_type = Counter()
    composio = Counter()
    blockers = Counter()
    by_cat = defaultdict(lambda: {"access": Counter(), "verdict": Counter(),
                                  "mcp_official": 0, "composio": 0})

    for r in RESULTS:
        for m in r["auth_methods"]:
            auth[m] += 1
        auth_combo[" + ".join(sorted(r["auth_methods"]))] += 1
        access[r["access"]] += 1
        verdict[r["buildability"]["verdict"]] += 1
        mcp[r["existing_mcp"]["exists"]] += 1
        api_type[r["api_surface"]["type"]] += 1
        composio["yes" if r["composio_toolkit"] else "no"] += 1
        if r["buildability"]["verdict"] != "green":
            b = r["buildability"]["blocker"].strip()
            if b and b.lower() != "none":
                blockers[b] += 1
        c = by_cat[r["category"]]
        c["access"][r["access"]] += 1
        c["verdict"][r["buildability"]["verdict"]] += 1
        if r["existing_mcp"]["exists"] == "official":
            c["mcp_official"] += 1
        if r["composio_toolkit"]:
            c["composio"] += 1

    analysis = {
        "n": len(RESULTS),
        "auth_methods": dict(auth.most_common()),
        "auth_combos": dict(auth_combo.most_common()),
        "access": dict(access.most_common()),
        "buildability": dict(verdict.most_common()),
        "existing_mcp": dict(mcp.most_common()),
        "api_type": dict(api_type.most_common()),
        "composio_toolkit": dict(composio.most_common()),
        "blockers_raw": dict(blockers.most_common()),
        "by_category": {k: {"access": dict(v["access"]),
                            "verdict": dict(v["verdict"]),
                            "mcp_official": v["mcp_official"],
                            "composio": v["composio"]}
                        for k, v in by_cat.items()},
    }
    OUT.write_text(json.dumps(analysis, indent=1))

    print(f"n={analysis['n']}")
    for key in ("auth_methods", "access", "buildability", "existing_mcp",
                "api_type", "composio_toolkit"):
        print(f"{key}: {analysis[key]}")
    print("\nby category (verdict green/yellow/red):")
    for cat, v in analysis["by_category"].items():
        print(f"  {cat}: {v['verdict']}  official MCPs: {v['mcp_official']}  composio: {v['composio']}")


if __name__ == "__main__":
    main()
