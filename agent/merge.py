#!/usr/bin/env python3
"""Merge data/raw/cat*.json into data/results.json, validating against the schema.

Pure-stdlib validation (enum + required-field checks), so no dependencies.
Run:  python3 agent/merge.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
OUT = ROOT / "data" / "results.json"

ACCESS_ENUM = {"self_serve_free", "self_serve_trial", "paid_plan_required",
               "admin_approval", "partner_gated", "no_public_api"}
AUTH_ENUM = {"OAuth2", "API key", "Basic", "Token", "JWT", "HMAC",
             "AWS SigV4", "Session", "None/Public", "Other"}
VERDICT_ENUM = {"green", "yellow", "red"}
MCP_ENUM = {"official", "community", "none_found"}
CONF_ENUM = {"high", "medium", "low"}
REQUIRED = ["id", "name", "category", "one_liner", "auth_methods", "access",
            "api_surface", "existing_mcp", "composio_toolkit", "buildability",
            "evidence", "confidence"]


def validate(row: dict) -> list:
    errs = []
    for k in REQUIRED:
        if k not in row:
            errs.append(f"missing {k}")
    if errs:
        return errs
    if row["access"] not in ACCESS_ENUM:
        errs.append(f"bad access: {row['access']}")
    for m in row["auth_methods"]:
        if m not in AUTH_ENUM:
            errs.append(f"bad auth method: {m}")
    if row["buildability"].get("verdict") not in VERDICT_ENUM:
        errs.append(f"bad verdict: {row['buildability'].get('verdict')}")
    if row["existing_mcp"].get("exists") not in MCP_ENUM:
        errs.append(f"bad mcp: {row['existing_mcp'].get('exists')}")
    if row["confidence"] not in CONF_ENUM:
        errs.append(f"bad confidence: {row['confidence']}")
    if len(row.get("evidence", [])) < 2:
        errs.append("fewer than 2 evidence entries")
    for ev in row.get("evidence", []):
        if not str(ev.get("url", "")).startswith("http"):
            errs.append(f"non-http evidence url: {ev.get('url')}")
    return errs


def main():
    rows, problems = [], []
    for f in sorted(RAW_DIR.glob("cat*.json"),
                    key=lambda p: int(p.stem.replace("cat", ""))):
        batch = json.loads(f.read_text())
        for row in batch:
            errs = validate(row)
            if errs:
                problems.append((f.name, row.get("id"), row.get("name"), errs))
            rows.append(row)

    rows.sort(key=lambda r: r["id"])
    ids = [r["id"] for r in rows]
    missing = sorted(set(range(1, 101)) - set(ids))
    dupes = sorted({i for i in ids if ids.count(i) > 1})

    print(f"rows: {len(rows)}  missing ids: {missing or 'none'}  dupes: {dupes or 'none'}")
    for fname, rid, name, errs in problems:
        print(f"  {fname} #{rid} {name}: {'; '.join(errs)}")

    OUT.write_text(json.dumps(rows, indent=1))
    print(f"wrote {OUT}")
    if problems or missing or dupes:
        sys.exit(1)


if __name__ == "__main__":
    main()
