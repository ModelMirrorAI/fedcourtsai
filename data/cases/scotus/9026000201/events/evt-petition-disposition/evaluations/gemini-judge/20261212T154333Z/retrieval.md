# Evaluator Retrieval Log (`scotus/9026000201` — `evt-petition-disposition`)

## Placement-Time Statpack Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000201/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` (and matching checks for `claude-baseline` and `gemini-baseline`): reconstructed commit `ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`statpack_digest: sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, landed `2026-11-09T14:37:29+00:00`) to verify base-rate figures quoted in each candidate's `reasoning.md`.

## Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 26-199`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Purpose: Checked companion docket `scotus/9026000199` (*Horseracing Integrity and Safety Authority, Inc. v. National Horsemen's Benevolent and Protective Association*) solely to audit `gemini-baseline`'s `reasoning.md` assertion about cert-stage amicus filings across Nos. `26-199` and `26-201` (confirming `26-199` listed only two amicus filers, `Repole Stable, Inc.` and `Alexander Volokh, Cato Institute, and Competitive Enterprise Institute`, rather than 10 amicus briefs). Not used to settle any claim in `predicted_reasoning_review`.
2. `uv run fedcourts query --court scotus --docket-number 25-1325`
   - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Purpose: Verified the *Oklahoma v. United States* (`scotus/73500226`) corpus row cited in `claude-baseline` and `gemini-baseline`'s `reasoning.md`. Not used to settle any claim in `predicted_reasoning_review`, which was graded strictly against the staged record of `scotus/9026000201`.

## CourtListener MCP and Web Searches

- No CourtListener MCP calls and no web searches were run.
