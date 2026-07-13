#!/usr/bin/env python3
"""Apply human-adjudicated corrections to data/results.json.

Input: verify/corrections.json — a list of
  {"id": 53, "field": "access", "old": "...", "new": "...",
   "evidence_url": "...", "adjudication": "why the verifier was right/wrong"}

Only corrections a human has reviewed belong in that file; this script is the
last step of the verification loop, not an automatic overwrite. Every applied
correction is also appended to the row's evidence and logged in
verify/corrections_applied.json so the before/after accuracy delta is auditable.

Run:  python3 verify/apply_corrections.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS_PATH = ROOT / "data" / "results.json"
CORR_PATH = ROOT / "verify" / "corrections.json"
LOG_PATH = ROOT / "verify" / "corrections_applied.json"

FIELD_SETTERS = {
    "auth_methods": lambda r, v: r.__setitem__("auth_methods", v),
    "access": lambda r, v: r.__setitem__("access", v),
    "api_surface.type": lambda r, v: r["api_surface"].__setitem__("type", v),
    "api_surface.breadth": lambda r, v: r["api_surface"].__setitem__("breadth", v),
    "existing_mcp.exists": lambda r, v: r["existing_mcp"].__setitem__("exists", v),
    "buildability.verdict": lambda r, v: r["buildability"].__setitem__("verdict", v),
    "buildability.blocker": lambda r, v: r["buildability"].__setitem__("blocker", v),
    "composio_toolkit": lambda r, v: r.__setitem__("composio_toolkit", v),
}


def main():
    results = json.loads(RESULTS_PATH.read_text())
    corrections = json.loads(CORR_PATH.read_text())
    by_id = {r["id"]: r for r in results}
    applied = []

    for c in corrections:
        row = by_id[c["id"]]
        setter = FIELD_SETTERS[c["field"]]
        setter(row, c["new"])
        if c.get("evidence_url"):
            row["evidence"].append({"claim": c["field"].split(".")[0],
                                    "url": c["evidence_url"]})
        applied.append(c)
        print(f"#{c['id']} {row['name']}: {c['field']}  {c['old']!r} -> {c['new']!r}")

    RESULTS_PATH.write_text(json.dumps(results, indent=1))
    LOG_PATH.write_text(json.dumps(applied, indent=1))
    print(f"applied {len(applied)} corrections; log at {LOG_PATH}")


if __name__ == "__main__":
    main()
