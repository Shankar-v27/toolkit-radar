#!/usr/bin/env python3
"""Verification loop 1: evidence-URL liveness check.

Every claim in data/results.json cites a URL. A research agent that hallucinates
sources produces dead or redirected links, so we HEAD/GET every evidence URL and
record the status. Output: verify/url_report.json + summary to stdout.

Run:  python3 verify/check_urls.py
"""
import json
import pathlib
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = json.loads((ROOT / "data" / "results.json").read_text())
OUT = ROOT / "verify" / "url_report.json"

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def check(url: str) -> dict:
    # curl handles redirects/TLS quirks better than urllib; -I first, GET fallback
    def status(extra):
        try:
            r = subprocess.run(
                ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                 "-A", UA, "--max-time", "20", "-L", *extra, url],
                capture_output=True, text=True, timeout=30)
            return int(r.stdout.strip() or 0)
        except Exception:
            return 0

    code = status(["-I"])
    if code in (0, 403, 405, 429, 999):  # HEAD blocked or rate-limited -> try GET
        code = status([])
    return {"url": url, "status": code, "ok": 200 <= code < 400}


def main():
    tasks = []
    for row in RESULTS:
        for ev in row.get("evidence", []):
            tasks.append((row["id"], row["name"], ev.get("claim"), ev.get("url")))

    urls = sorted({t[3] for t in tasks})
    with ThreadPoolExecutor(max_workers=16) as pool:
        by_url = {r["url"]: r for r in pool.map(check, urls)}

    rows_by_id = {r["id"]: r for r in RESULTS}
    report = []
    for rid, name, claim, url in tasks:
        r = by_url[url]
        # A 404 on composio.dev/toolkits/<slug> cited for a composio_toolkit=false
        # row is NEGATIVE EVIDENCE (proof of absence), not a dead link.
        negative = (r["status"] == 404 and claim == "composio"
                    and "composio.dev" in url
                    and not rows_by_id[rid].get("composio_toolkit"))
        report.append({"id": rid, "app": name, "claim": claim, "url": url,
                       "status": r["status"], "ok": r["ok"],
                       "negative_evidence": negative})

    dead = [r for r in report if not r["ok"] and not r["negative_evidence"]]
    negatives = [r for r in report if r["negative_evidence"]]
    # 400/403/429/999 on big bot-shielded domains means blocking, not a dead link
    BOT_SHIELDED = ("facebook.com", "linkedin.com", "ahrefs.com", "pitchbook.com")
    blocked = [r for r in dead if r["status"] in (403, 429, 999)
               or (r["status"] == 400 and any(d in r["url"] for d in BOT_SHIELDED))]
    hard_dead = [r for r in dead if r not in blocked]

    OUT.write_text(json.dumps({
        "total_citations": len(report),
        "unique_urls": len(urls),
        "ok": len(report) - len(dead) - len(negatives),
        "negative_evidence": len(negatives),
        "bot_blocked": len(blocked),
        "dead": len(hard_dead),
        "dead_list": hard_dead,
        "blocked_list": blocked,
        "all": report,
    }, indent=1))

    print(f"citations: {len(report)}  ok: {len(report)-len(dead)-len(negatives)}  "
          f"negative-evidence 404s: {len(negatives)}  "
          f"bot-blocked: {len(blocked)}  dead: {len(hard_dead)}")
    for r in hard_dead:
        print(f"  DEAD [{r['status']}] #{r['id']} {r['app']} ({r['claim']}): {r['url']}")


if __name__ == "__main__":
    main()
