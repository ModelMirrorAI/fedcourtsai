# Retrieval

- No corpus query, CourtListener lookup or web search.
- `uv run fedcourts statpack-at data/cases/scotus/73500260/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` — rebuilt the statpack in force at the candidates' shared run id (build eb6830084a18, landed 2026-10-19, no alternative build) to check their salience-band anchor figures. All three candidates share that run id, so one rebuild served all.
- Otherwise only the provisioned inputs: event, outcome, the 2026-12-07 snapshot, the petition, brief in opposition, and the blinded candidate directories.
