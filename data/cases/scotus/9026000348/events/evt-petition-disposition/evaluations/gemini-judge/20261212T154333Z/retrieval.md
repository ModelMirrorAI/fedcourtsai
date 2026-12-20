# Evaluator Retrieval Log — `scotus/9026000348` (`evt-petition-disposition`, run `20261212T154333Z`)

## 1. Prediction-Time Statpack Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at "data/cases/scotus/9026000348/record/blinded/gemini-baseline/" --ref HEAD --out-dir "/tmp/statpack-at/gemini-baseline"` (and identical runs for `claude-baseline` and `codex-baseline`)
  - Reconstructed prediction-time statpack build `a0d62ae61654bc0a58a6437b888a34a2a248cb94` (`digest: sha256:43224abac2bb0f0345ecf1f208a4c5c1229f4514030d2604ba6ab51a139bed19`, landed `2026-11-23T06:02:06+00:00`) in scratch `/tmp/statpack-at/` to audit each candidate's base-rate citations against the exact statpack in force at `run_id = 20261124T010551Z` (no corpus reads).
- `uv run fedcourts paths --court scotus --docket 9026000348 --event evt-petition-disposition --role evaluator`
  - Verified evaluator output path structure (no corpus reads).

## 2. CourtListener MCP Lookups

- `mcp_courtlistener_analyze_citations` on `"NLRB v. SW General, Inc., 580 U.S. 288 (2017); Arthrex, Inc. v. Smith & Nephew, Inc., 35 F.4th 1328 (Fed. Cir. 2022)."`
  - Verified 2 of 2 citations: `580 U.S. 288` (*Nat'l Labor Relations Bd. v. SW Gen., Inc.*, cluster `4376985`, 2017-03-21) and `35 F.4th 1328` (*Arthrex, Inc. v. Smith & Nephew, Inc.*, cluster `6472720`, 2022-05-27).

## 3. Corpus Queries and Web Searches

- No `fedcourts query` / `fedcourts open-events` corpus queries were needed or executed.
- No web searches were executed.
