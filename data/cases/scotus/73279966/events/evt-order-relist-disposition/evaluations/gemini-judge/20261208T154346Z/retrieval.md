# Evaluator Retrieval Log — `scotus/73279966` / `evt-order-relist-disposition` (`gemini-judge`, `20261208T154346Z`)

## 1. Placement-Time Statpack Reconstruction (`fedcourts statpack-at`)

Because the committed `metrics/statpack.md` had refreshed since the November 9, 2026 prediction run (`20261109T212928Z`), each candidate's placement-time statpack build was reconstructed outside the working tree into `/tmp/statpack-at/` to verify its cited base-rate figures:

- `uv run fedcourts statpack-at data/cases/scotus/73279966/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  - Resolved `build_sha`: `ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`digest`: `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, landed `2026-11-09T14:37:29+00:00`).
- `uv run fedcourts statpack-at data/cases/scotus/73279966/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
  - Resolved `build_sha`: `ca0c9e1a49e292692bdc5b092cd9f868561169b8`.
- `uv run fedcourts statpack-at data/cases/scotus/73279966/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Resolved `build_sha`: `ca0c9e1a49e292692bdc5b092cd9f868561169b8`.

## 2. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 26-71`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Used for background context on companion Ninth Circuit petition *The GEO Group, Inc. v. Bob Ferguson, Governor of Washington, et al.*, No. 26-71 (`scotus/9026000071`), referenced in the candidates' rationales (not used to settle any forecast-document claim beyond the staged record of No. 25-828).

## 3. CourtListener MCP and Web Searches

- **CourtListener MCP calls:** None.
- **Web searches / fetches:** None.
