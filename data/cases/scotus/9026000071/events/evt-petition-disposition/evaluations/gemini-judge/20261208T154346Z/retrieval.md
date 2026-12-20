# Evaluator Retrieval Log

## Corpus lookups

1. `uv run fedcourts query --help` — inspected structured filter flags before querying (no corpus transfer).
2. `uv run fedcourts query --court scotus --docket-number 25-828`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Retrieved corpus metadata for companion petition *The GEO Group, Inc. v. Ugochukwu Nwauzor, et al.*, No. 25-828 (`scotus/73279966`), for background context on the related petition discussed in the cert filings (note: `predicted_reasoning_review` central claims were checked strictly against `scotus/9026000071`'s staged record per the prompt contract).

## Statpack and historical base-rate verification

1. Read committed `metrics/statpack.md` (`sal-v10`).
2. Reconstructed the prediction-time statpack in force when `codex-baseline`, `gemini-baseline`, and `claude-baseline` ran (`run_id: 20261011T142504Z` -> `build_sha: 0918fb18e74fb89adc9a0882411996400986925e`, `digest: sha256:63295af7c6e50f69b51af1f372c8a86dd6e8a398f9e6bc408c56fd8af8ccaf4d`, `sal-v4`) via:
   - `uv run fedcourts statpack-at data/cases/scotus/9026000071/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
   - `uv run fedcourts statpack-at data/cases/scotus/9026000071/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
   - `uv run fedcourts statpack-at data/cases/scotus/9026000071/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

## CourtListener MCP and web searches

- None.
