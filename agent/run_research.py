#!/usr/bin/env python3
"""Research pipeline orchestrator.

Fans out one headless Claude agent per category (10 apps each). Each agent
searches the web, fetches official docs, and writes a strict-JSON findings
file to data/raw/cat<N>.json conforming to agent/schema.json.

Requires the `claude` CLI (Claude Code) on PATH and an authenticated session.
Run:  python3 agent/run_research.py [--categories 1,2,3] [--parallel 4]
"""
import argparse
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = pathlib.Path(__file__).resolve().parent.parent
APPS = json.loads((ROOT / "data" / "apps.json").read_text())
SCHEMA_FILE = ROOT / "agent" / "schema.json"
TEMPLATE = (ROOT / "agent" / "prompt_template.txt").read_text()
RAW_DIR = ROOT / "data" / "raw"


def build_prompt(cat_index: int, category: str, apps: list) -> str:
    out_file = RAW_DIR / f"cat{cat_index}.json"
    app_lines = "\n".join(f"{a['id']}|{a['name']}|{a['hint']}" for a in apps)
    return (
        TEMPLATE.replace("{N}", str(len(apps)))
        .replace("{CATEGORY}", category)
        .replace("{OUT_FILE}", str(out_file))
        .replace("{SCHEMA_FILE}", str(SCHEMA_FILE))
        .replace("{APP_LINES}", app_lines)
    )


def run_agent(cat_index: int, category: str, apps: list) -> tuple:
    prompt = build_prompt(cat_index, category, apps)
    cmd = [
        "claude", "-p", prompt,
        "--allowedTools", "WebSearch,WebFetch,Read,Write",
        "--max-turns", "120",
        "--output-format", "text",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    out_file = RAW_DIR / f"cat{cat_index}.json"
    ok = out_file.exists()
    if ok:
        try:
            rows = json.loads(out_file.read_text())
            ok = isinstance(rows, list) and len(rows) == len(apps)
        except json.JSONDecodeError:
            ok = False
    return cat_index, ok, proc.stdout[-500:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--categories", default="", help="comma-separated 1-10; default all")
    ap.add_argument("--parallel", type=int, default=4)
    args = ap.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    categories = APPS["meta"]["categories"]
    wanted = (
        [int(x) for x in args.categories.split(",") if x]
        if args.categories
        else list(range(1, len(categories) + 1))
    )

    jobs = []
    for i in wanted:
        category = categories[i - 1]
        apps = [a for a in APPS["apps"] if a["category"] == category]
        jobs.append((i, category, apps))

    failures = []
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futures = {pool.submit(run_agent, *j): j[0] for j in jobs}
        for fut in as_completed(futures):
            idx, ok, tail = fut.result()
            print(f"[cat{idx}] {'OK' if ok else 'FAILED'}")
            if not ok:
                failures.append(idx)
                print(f"  agent output tail: {tail}", file=sys.stderr)

    if failures:
        print(f"\nRe-run failed categories with: --categories {','.join(map(str, failures))}")
        sys.exit(1)
    print("\nAll categories done. Next: python3 agent/merge.py")


if __name__ == "__main__":
    main()
