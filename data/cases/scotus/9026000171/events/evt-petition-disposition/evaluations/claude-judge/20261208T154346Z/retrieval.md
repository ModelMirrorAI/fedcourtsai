# Retrieval log

No corpus query, CourtListener lookup or web search.

Beyond the provisioned inputs (event, outcome, `record/context.json`, the 2026-12-07 snapshot, questions presented, and the three blinded candidates), one local command:

- `uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` — resolved build `886549a3ac32` (landed 2026-10-13, `alternative_sha` null). Used its sal-v4 band table to check the candidates' pooled baseline figure (denominators 2017–2025 sum to 12,877). All three candidates ran the same day against the same snapshot date, so the one build was used for each.
