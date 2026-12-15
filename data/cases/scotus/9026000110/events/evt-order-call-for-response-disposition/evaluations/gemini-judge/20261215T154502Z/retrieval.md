# Retrieval Log — `gemini-judge` (`20261215T154502Z`)

## Local CLI Lookups (`fedcourts`)

1. `uv run fedcourts statpack-at data/cases/scotus/9026000110/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
   - Resolved all three candidates' recorded `statpack_digest` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`) to commit `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`landed_at: 2026-11-16T06:03:46+00:00`, `alternative_sha: null`) so candidate base-rate citations could be checked against the `sal-v8` statpack build in force on `2026-11-19` rather than the later `sal-v10` committed pack.
2. `uv run fedcourts paths --court scotus --docket 9026000110 --event evt-order-call-for-response-disposition --role evaluator` (invoked initially with `--actor`, then `--help` to inspect CLI flags).

No `fedcourts query` corpus lookups were run (`ranged corpus reads`: none).

## CourtListener MCP Lookups

1. `mcp_courtlistener_read_document(opinion_id=9942065, chunk_index=0, chunk_size=5000)` — returned `"No text is available for this document."` (unauthenticated evaluate-cell environment).
2. `mcp_courtlistener_read_document(opinion_id=11086518, chunk_index=0, chunk_size=5000)` — returned `"No text is available for this document."` (unauthenticated evaluate-cell environment).

## Web Searches

None.
