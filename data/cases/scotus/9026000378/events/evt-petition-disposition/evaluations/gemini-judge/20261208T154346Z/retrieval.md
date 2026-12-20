# Evaluator Retrieval Log

## Statpack History Verification (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000378/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` (and matching checks for `codex-baseline` and `claude-baseline`, plus extraction to `/home/runner/.gemini/tmp/fedcourtsai/statpack-at` for file inspection): resolved `build_sha` `f0a8cabd41e643e9a1441db9518d722d427a1768` (`digest` `sha256:b122cc43052b1328321031e3615601101a1b85c7dcdc87d23e5436373b03f133`) at prediction run `20261108T010928Z` to verify each candidate's quoted base-rate statistics.

## Corpus Queries, CourtListener MCP, and Web Searches

- No `fedcourts query` / `open-events` corpus lookups, CourtListener MCP calls, or web searches were needed beyond the provisioned cell inputs and historical statpack build.
