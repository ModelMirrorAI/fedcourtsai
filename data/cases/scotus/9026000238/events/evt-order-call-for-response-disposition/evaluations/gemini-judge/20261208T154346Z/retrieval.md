# Retrieval log

## Corpus lookups (`fedcourts query`)

- `uv run fedcourts query --court scotus --docket-number 24-1016`
  - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
  - Checked the corpus record for companion case *RiseandShine Corporation, dba Rise Brewing v. PepsiCo, Inc.*, No. 24-1016 (`scotus/72483489`), referenced in the petition's alternative hold argument and cited by `claude-baseline` and `codex-baseline`.

## Historical statpack reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Reconstructed statpack build `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, landed `2026-10-28T13:56:30-04:00`) for all three candidates (`run_id: 20261029T142045Z`) to verify their cited `sal-v4` and marginal cert base-rate figures.

## CourtListener MCP and web searches

- No CourtListener MCP lookups and no web searches were performed.
