# Retrieval

No corpus query, CourtListener MCP lookup or web search.

Beyond the provisioned inputs, one local rebuild of the statpack each candidate was placed against, to check base-rate figures:

- `uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` — build 886549a3ac32 (landed 2026-10-13), no alternative.
- The same for `claude-baseline` — same build. `gemini-baseline` ran the same day and was graded against that build too.

Read the sal-v4 salience-band table in that build's `statpack.md`.
