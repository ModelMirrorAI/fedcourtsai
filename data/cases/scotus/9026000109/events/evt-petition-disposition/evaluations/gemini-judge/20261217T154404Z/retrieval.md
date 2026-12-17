# Retrieval Log (`scotus/9026000109`, `evt-petition-disposition`, run `20261217T154404Z`)

## 1. Corpus CLI Lookups

- None (`uv run fedcourts query` and `uv run fedcourts open-events` were not invoked; case facts and outcome were verified directly from the staged `record/` and `outcome.json`).
- Historical statpack reconstruction (git statpack history only, inside the blind):
  - `uv run fedcourts statpack-at data/cases/scotus/9026000109/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> resolved `build_sha = 17af8b835a9e3084235113a95a265347bd0bd2ba` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, landed `2026-12-07T06:02:13+00:00`).
  - `uv run fedcourts statpack-at data/cases/scotus/9026000109/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` -> resolved `build_sha = 17af8b835a9e3084235113a95a265347bd0bd2ba`.
  - `uv run fedcourts statpack-at data/cases/scotus/9026000109/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> resolved `build_sha = 17af8b835a9e3084235113a95a265347bd0bd2ba`.

## 2. CourtListener MCP Lookups

- None.

## 3. Web Searches (`mcp:websearch:web_search`)

Used solely for post-decision stakes/reaction context on the `big_case` judge's read:

1. Query: `"Simplot" "Shoshone-Bannock" Supreme Court certiorari granted December 2026` (`max_results: 5`) — returned pre-grant docket/case-tracker and environmental-law bulletin entries summarizing `Nos. 26-96` and `26-109`.
2. Query: `"Shoshone-Bannock" OR "26-109" OR "26-96" "December 16, 2026" Supreme Court` (`max_results: 5`) — returned Earthjustice bulletin, DOJ OSG brief listing for `No. 26-96`, and amicus PDF snippet for `Nos. 26-96` and `26-109`.
