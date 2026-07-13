#!/usr/bin/env python3
"""Verification loop 2: adversarial re-check of a stratified sample.

Picks N apps (default 20, 2 per category — deterministic, seeded) and spawns an
independent verifier agent per app. The verifier never sees the researcher's
reasoning, only its answers, and is instructed to try to REFUTE each field
against official docs. Disagreements are written to verify/sample_report.json
for a human to adjudicate; adjudicated corrections are then applied to
data/results.json by verify/apply_corrections.py.

Requires the `claude` CLI on PATH.
Run:  python3 verify/verify_sample.py [--n 20] [--parallel 4]
"""
import argparse
import json
import pathlib
import random
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = json.loads((ROOT / "data" / "results.json").read_text())
OUT = ROOT / "verify" / "sample_report.json"

PROMPT = """You are an adversarial fact-checker. Below is a research row about the app "{name}" produced by another agent. Your job is to try to REFUTE each answer against OFFICIAL documentation using WebSearch and WebFetch. Do not trust the row; verify each field independently. Fetch the vendor's actual auth docs and pricing/developer-program pages.

Row under test:
{row}

Check these fields: auth_methods, access ({access_enum}), api_surface.type, existing_mcp.exists, buildability.verdict.

Return ONLY a JSON object (no prose) with this shape:
{{"id": {id}, "name": "{name}",
 "fields": {{
   "auth_methods": {{"verdict": "confirm|refute|unclear", "correct_value": <value or null>, "evidence_url": "..."}},
   "access": {{"verdict": "confirm|refute|unclear", "correct_value": <value or null>, "evidence_url": "..."}},
   "api_surface_type": {{"verdict": "confirm|refute|unclear", "correct_value": <value or null>, "evidence_url": "..."}},
   "existing_mcp": {{"verdict": "confirm|refute|unclear", "correct_value": <value or null>, "evidence_url": "..."}},
   "buildability_verdict": {{"verdict": "confirm|refute|unclear", "correct_value": <value or null>, "evidence_url": "..."}}
 }},
 "notes": "one line"}}

Rules: "refute" only with an official-docs URL proving the correct value. If docs are ambiguous or unreachable, use "unclear", never guess."""

ACCESS_ENUM = "self_serve_free | self_serve_trial | paid_plan_required | admin_approval | partner_gated | no_public_api"


def pick_sample(n: int) -> list:
    by_cat = defaultdict(list)
    for r in RESULTS:
        by_cat[r["category"]].append(r)
    rng = random.Random(42)  # deterministic so the sample is reproducible
    per_cat = max(1, n // len(by_cat))
    sample = []
    for cat, rows in sorted(by_cat.items()):
        sample.extend(rng.sample(rows, min(per_cat, len(rows))))
    return sample[:n]


def verify_one(row: dict) -> dict:
    slim = {k: row[k] for k in ("id", "name", "category", "auth_methods", "access",
                                "api_surface", "existing_mcp", "buildability")}
    prompt = PROMPT.format(name=row["name"], row=json.dumps(slim, indent=1),
                           id=row["id"], access_enum=ACCESS_ENUM)
    proc = subprocess.run(
        ["claude", "-p", prompt, "--allowedTools", "WebSearch,WebFetch",
         "--max-turns", "40", "--output-format", "text"],
        capture_output=True, text=True, timeout=1200)
    text = proc.stdout.strip()
    start, end = text.find("{"), text.rfind("}")
    try:
        return json.loads(text[start:end + 1])
    except (json.JSONDecodeError, ValueError):
        return {"id": row["id"], "name": row["name"], "error": "unparseable", "raw": text[-300:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--parallel", type=int, default=4)
    args = ap.parse_args()

    sample = pick_sample(args.n)
    print(f"verifying {len(sample)} apps: {[r['name'] for r in sample]}")

    reports = []
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futures = {pool.submit(verify_one, r): r for r in sample}
        for fut in as_completed(futures):
            rep = fut.result()
            reports.append(rep)
            refuted = [k for k, v in rep.get("fields", {}).items()
                       if v.get("verdict") == "refute"]
            print(f"  #{rep.get('id')} {rep.get('name')}: "
                  f"{'REFUTED ' + ','.join(refuted) if refuted else 'confirmed'}")

    reports.sort(key=lambda r: r.get("id", 0))
    OUT.write_text(json.dumps(reports, indent=1))
    print(f"wrote {OUT} — adjudicate refutations by hand, then apply corrections")


if __name__ == "__main__":
    main()
