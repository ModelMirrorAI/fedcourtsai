# Evaluator Retrieval Log

## Prediction-Time Statpack Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/codex-baseline/ --ref origin/main --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/codex-baseline`
  - Result across all three candidates (`run_id = 20261029T142045Z`): `build_sha = 7bcde3b105cb212283905eda17b827efc188e80c` (`digest = sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, `alternative_sha = null`). Used to verify all three candidates' `sal-v4` base-rate citations.

## Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 25-1359`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Checked companion Third Circuit petition (*TitleMax of Virginia, Inc., et al. v. Wendy S. Spicher*, No. 25-1359) for context on companion-case posture (`disposition = "denied"`, `date_cert_denied = "2026-12-07"`, `distributed_for_conference = "2026-12-04"`, `distribution_count = 2`).
2. `uv run fedcourts query --court scotus --docket-number 26-271` (executed twice; second call hit warm local service cache)
   - Second call stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Checked parallel Fourth Circuit petition (*TitleMax of South Carolina, Inc. v. Wendy Spicher*, No. 26-271; `disposition = "denied"`, `date_cert_denied = "2026-12-07"`, `distributed_for_conference = "2026-12-04"`, `distribution_count = 1`).

## CourtListener MCP and Web Searches

- None.
