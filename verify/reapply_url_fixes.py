#!/usr/bin/env python3
"""Replay loop-1 evidence-URL fixes (verify/url_fixes_applied.json) onto
data/results.json. Idempotent. Must run after agent/merge.py, since merge
rebuilds results.json from the raw batches.

Run:  python3 verify/reapply_url_fixes.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS_PATH = ROOT / "data" / "results.json"
FIXES_PATH = ROOT / "verify" / "url_fixes_applied.json"

# Note-level precision fixes from loop 2 (verifier caveats that don't change
# any verified field value, so they live here rather than corrections.json).
NOTE_FIXES = [
    {"id": 91, "path": ("api_surface", "notes"),
     "value": ("v1alpha Discovery Engine endpoints: create/get/list/batchDelete/share notebooks plus "
               "add/manage data sources (Docs, Slides, text, web, YouTube). Audio-overview generation IS exposed "
               "(notebooks.audioOverviews.create); chat completion is not."),
     "extra_evidence": {"claim": "api_surface",
                        "url": "https://docs.cloud.google.com/gemini/enterprise/notebooklm-enterprise/docs/api-audio-overview"}},
    {"id": 92, "path": ("buildability", "blocker"),
     "value": ("Public API is gated to Enterprise workspaces with account-manager enablement; "
               "no self-serve credentials for individual developers (the official MCP article does not state "
               "the same gate for MCP).")},
]


def main():
    rows = json.loads(RESULTS_PATH.read_text())
    by_id = {r["id"]: r for r in rows}

    n = 0
    for fix in json.loads(FIXES_PATH.read_text()):
        for ev in by_id[fix["id"]]["evidence"]:
            if ev["url"] == fix["old"]:
                ev["url"] = fix["new"]
                n += 1

    for nf in NOTE_FIXES:
        obj = by_id[nf["id"]]
        parent, key = nf["path"]
        obj[parent][key] = nf["value"]
        extra = nf.get("extra_evidence")
        if extra and extra["url"] not in [e["url"] for e in obj["evidence"]]:
            obj["evidence"].append(extra)
        n += 1

    RESULTS_PATH.write_text(json.dumps(rows, indent=1))
    print(f"replayed {n} URL/note fixes")


if __name__ == "__main__":
    main()
