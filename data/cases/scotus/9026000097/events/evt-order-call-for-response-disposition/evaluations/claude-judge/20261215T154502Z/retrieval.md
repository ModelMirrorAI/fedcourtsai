# Retrieval log

No corpus queries, CourtListener MCP lookups, or web searches.

Beyond the provisioned inputs (event, outcome, blinded candidates, `record/snapshots/2026-12-14.json`, `record/documents/petition.txt` and `appendix.txt` for name checks), one base-rate tool was used:

- `uv run fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` and the same for `gemini-baseline` — both resolved to build `7bcde3b105cb` (landed 2026-10-28, `alternative_sha` null). Candidates' base-rate figures were graded against that build's `statpack.md`, not the currently committed pack. No `ranged corpus reads` line (the command reads statpack history only).
