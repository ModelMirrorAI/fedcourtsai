# Evaluator Retrieval Log (`gemini-judge`, `20261212T154333Z`)

- `uv run fedcourts paths --court scotus --docket 9026000304 --event evt-order-relist-disposition --role evaluator` — resolved canonical case, event, and outcome paths.
- `uv run fedcourts statpack-at data/cases/scotus/9026000304/record/blinded/claude-baseline/` (and for `codex-baseline/` and `gemini-baseline/`) — resolved and rendered prediction-time statpack build `17af8b835a9e3084235113a95a265347bd0bd2ba` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, landed `2026-12-07T06:02:13+00:00`) into scratch space to verify each candidate's cited statpack figures against the pack in force at prediction time (`20261207T170731Z`).
- Read committed `metrics/statpack.md` alongside provisioned inputs under `data/cases/scotus/9026000304/events/evt-order-relist-disposition/` and `data/cases/scotus/9026000304/record/`.
- No `fedcourts query` corpus lookups, no CourtListener MCP calls, and no web searches were needed beyond the provisioned inputs and `statpack-at`.
