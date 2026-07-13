# Toolkit Radar — researching 100 apps for agent-toolkit buildability

Take-home for the Composio AI Product Ops Intern role. An agent pipeline researches
100 apps (auth, self-serve vs gated access, API surface, existing MCPs, Composio
coverage, buildability verdict), verifies its own answers, and publishes the
findings as a single self-explanatory case-study page.

**Live case study:** https://shankar-v27.github.io/toolkit-radar/ (GitHub Pages, served from `docs/`).

## Layout

```
data/apps.json          the 100-app research set (10 categories)
agent/schema.json       strict JSON schema every research row must satisfy
agent/prompt_template.txt  the research brief given to each category agent
agent/run_research.py   orchestrator: 1 headless Claude agent per category, fan-out
agent/merge.py          merge + validate raw batches -> data/results.json
agent/analyze.py        pattern aggregates -> data/analysis.json
verify/check_urls.py    loop 1: liveness-check every evidence URL
verify/verify_sample.py loop 2: adversarial re-check of a stratified sample
verify/apply_corrections.py  apply human-adjudicated fixes, keep an audit log
data/results.json       the 100 researched rows (final, post-correction)
docs/index.html         the case study (self-contained, no build step)
```

## How to run the research agent

Prereqs: Python 3.10+, the [Claude Code CLI](https://claude.com/claude-code)
installed and authenticated (`claude` on PATH). No other dependencies — stdlib only.

```bash
# 1. Research all 10 categories (4 agents in parallel; ~10-15 min)
python3 agent/run_research.py

# 2. Merge + validate into data/results.json
python3 agent/merge.py

# 3. Verification loop 1 — check every cited evidence URL is alive
python3 verify/check_urls.py

# 4. Verification loop 2 — adversarial re-check of a 20-app stratified sample
python3 verify/verify_sample.py --n 20

# 5. Adjudicate refutations by hand -> verify/corrections.json, then
#    (order matters: merge.py rebuilds results.json from raw, so fixes replay after it)
python3 verify/reapply_url_fixes.py
python3 verify/apply_corrections.py

# 6. Recompute aggregates for the page
python3 agent/analyze.py
```

## What the agent does, and where humans were needed

Each category agent receives 10 apps, the JSON schema, and a research brief. It
must fetch official docs (auth pages, pricing pages, developer-program pages),
search for existing MCP servers and Composio toolkits, and emit schema-valid
JSON with at least two evidence URLs per app. It is explicitly told to say
"unclear" and lower its confidence rather than guess.

Humans were needed for: adjudicating verifier refutations (loop 2 produces
claims, a person decides), spot-checking obscure apps with thin or absent docs,
and one agent that tried to delegate its work instead of doing it (redirected
mid-run). Details and the honest miss-list are on the case-study page.
