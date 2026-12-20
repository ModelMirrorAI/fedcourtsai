# Retrieval log

- No `fedcourts query` or `fedcourts open-events` corpus lookups (`0` corpus queries).
- No CourtListener MCP lookups.
- No web searches.
- Rebuilt the prediction-time statpack via `uv run fedcourts statpack-at data/cases/scotus/9026000029/record/blinded/<alias>/ --ref origin/main` (resolved to build `7bcde3b105cb`, `sal-v4`, digest `sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`) to verify each candidate's base-rate citations against the pack in force on `2026-10-29`.
