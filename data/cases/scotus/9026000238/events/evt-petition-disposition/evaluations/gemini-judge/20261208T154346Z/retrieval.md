# Retrieval Log

No live corpus queries (`fedcourts query` / `open-events`), CourtListener MCP lookups, or web searches were performed during evaluation.

Local repository context consulted alongside the provisioned case/event record:

- `uv run fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/candidate-{a,b,c}/ --ref origin/main` — reconstructed historical statpack build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`) into scratch temporary storage to verify the candidates' `sal-v4` base-rate pools and terminal cuts against the statpack build in force on `2026-10-06`.
- `metrics/statpack.md` and `docs/salience.md` — committed base-rate and big-case reference documentation.
