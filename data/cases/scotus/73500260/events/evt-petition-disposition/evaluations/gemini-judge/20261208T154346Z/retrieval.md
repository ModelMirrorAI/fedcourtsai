# Evaluator Retrieval Log (`scotus/73500260` — `evt-petition-disposition`)

- No `fedcourts query` or `fedcourts open-events` corpus lookups, no CourtListener MCP lookups, and no web searches were performed.
- Reconstructed the prediction-time statpack build via `uv run fedcourts statpack-at` against `origin/main` for `run_id = 20261025T012628Z`, resolving build `eb6830084a187953fd58b91cb3c9125fc6775a7b` (`sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`, landed `2026-10-19T08:07:55-04:00`), to verify each candidate's `sal-v4` base-rate table readings against the pack in force at prediction time.
