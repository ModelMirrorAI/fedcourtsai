# Retrieval Log — `gemini-judge` (`20261217T154404Z`)

## Prediction-Time Statpack Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000116/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` (and identical runs for `codex-baseline` and `gemini-baseline`): reconstructed statpack build `ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, landed `2026-11-09T14:37:29+00:00`) to verify each candidate's cited base-rate figures against the statpack build in force at prediction time (`20261109T171058Z`).

## Corpus CLI Lookups (`uv run fedcourts query`)

1. `uv run fedcourts query --help`
   - Inspected CLI filter options (no corpus transfer).
2. `uv run fedcourts query --court scotus --docket-number 25A1316`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Verified `gemini-baseline`'s factual claim regarding the prior June 2026 emergency stay application in *Wes Allen, Alabama Secretary of State, et al. v. Marcus Caster, et al.*, No. 25A1316 (`scotus/73500400`, decided `2026-06-02`), confirming two amicus briefs and Solicitor General D. John Sauer appearing for the United States.

## CourtListener MCP and Web Lookups

- None (per the forecast-grading boundary, no external post-decision opinion text or commentary was fetched beyond the staged record).
