#!/usr/bin/env python3
"""Emit the compact JSON payload embedded in site/index.html.

Run:  python3 site/build_data.py   -> prints JSON to stdout
      (site build: python3 site/build_data.py > site/data.json, then inject)
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
results = json.loads((ROOT / "data" / "results.json").read_text())
analysis = json.loads((ROOT / "data" / "analysis.json").read_text())
url_report = json.loads((ROOT / "verify" / "url_report.json").read_text())
corrections = json.loads((ROOT / "verify" / "corrections_applied.json").read_text())

apps = []
for r in results:
    apps.append({
        "id": r["id"],
        "name": r["name"],
        "cat": r["category"],
        "line": r["one_liner"],
        "auth": r["auth_methods"],
        "access": r["access"],
        "accessNote": r.get("access_notes", ""),
        "api": r["api_surface"]["type"],
        "breadth": r["api_surface"]["breadth"],
        "apiNote": r["api_surface"].get("notes", ""),
        "mcp": r["existing_mcp"]["exists"],
        "mcpNote": r["existing_mcp"].get("notes", ""),
        "composio": r["composio_toolkit"],
        "verdict": r["buildability"]["verdict"],
        "blocker": r["buildability"]["blocker"],
        "conf": r["confidence"],
        "ev": [{"c": e["claim"], "u": e["url"]} for e in r["evidence"]],
        "open": r.get("open_questions", ""),
    })

payload = {
    "apps": apps,
    "analysis": analysis,
    "verification": {
        "url_check": {k: url_report[k] for k in
                      ("total_citations", "unique_urls", "ok", "negative_evidence",
                       "bot_blocked", "dead")},
        "corrections": corrections,
    },
}
print(json.dumps(payload, separators=(",", ":")))
