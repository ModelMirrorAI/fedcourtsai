# Retrieval log (evaluator)

- No corpus queries (`fedcourts query` / `open-events`), no CourtListener MCP lookups, no web searches.
- Read the committed `metrics/statpack.md` (grep for the relist-0, amicus-0 and baseline-band rows, and for an Arizona originating-court row) to spot-check figures the candidates quoted.
- `uv run fedcourts statpack-at data/cases/scotus/9026000512/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`: resolved build `ca0c9e1a49e2` (landed 2026-11-09, digest `sha256:9da7dbfa…f653`, `alternative_sha` null). Used to confirm gemini-baseline's Arizona row (`ariz | 10 | 10 | 0 | denied 100.0%`), which the committed pack no longer renders. No `ranged corpus reads` line was printed.
