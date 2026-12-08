# Evaluator Retrieval Log (`scotus/9026000071`, `evt-order-relist-disposition`, `gemini-judge`)

## Corpus Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 25-828`
   - Stderr transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Purpose: Checked companion petition *The GEO Group, Inc. v. Nwauzor*, No. 25-828 (`scotus/73279966`), confirming pre-cutoff metadata cited by the candidates (`cvsg_date = "2026-05-18"`) and post-decision context for the evaluator's `big_case` read (`distribution_count = 4`, `date_cert_denied = "2026-12-07"`, `disposition = "denied"`).

## Historical Statpack Reconstruction (`fedcourts statpack-at`)

- Ran `uv run fedcourts statpack-at "data/cases/scotus/9026000071/record/blinded/<alias>/" --ref origin/main --out-dir "/home/runner/.gemini/tmp/fedcourtsai/statpack-at/<alias>"` for `codex-baseline`, `gemini-baseline`, and `claude-baseline`.
- Resolved build `ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`digest = sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, landed `2026-11-09T14:37:29+00:00`, `sal-v8`) for all three candidates and verified their cited statpack cuts against that build.

## CourtListener MCP and Web Searches

- None. All case-specific and lower-court citations were verified directly from the provisioned Supreme Court briefs and appendices in `data/cases/scotus/9026000071/record/documents/` and `record/snapshots/2026-12-07.json`.
