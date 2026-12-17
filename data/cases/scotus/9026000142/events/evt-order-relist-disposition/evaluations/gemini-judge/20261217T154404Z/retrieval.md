# Retrieval Log

No corpus (`fedcourts query` / `open-events`), CourtListener MCP, or web search lookups were performed beyond the provisioned inputs.

To verify the candidates' cited base-rate counts against the statpack build in force when they ran (`20261207T170731Z`), rebuilt the prediction-time statpack locally from repository statpack history:

- `uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/codex-baseline/ --ref HEAD --out-dir /tmp/statpack-at/codex-baseline` (and identical checks for `gemini-baseline` and `claude-baseline`) -> resolved `build_sha = 17af8b835a9e3084235113a95a265347bd0bd2ba` (`digest = sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, landed `2026-12-07T06:02:13+00:00`).
