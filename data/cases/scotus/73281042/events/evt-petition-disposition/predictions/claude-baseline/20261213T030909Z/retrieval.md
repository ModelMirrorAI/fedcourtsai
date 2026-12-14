# Retrieval log

- `metrics/statpack.md` (committed): salience-band table (sal-v10), CVSG-status cut, relist-count cut.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (unknown era `modern`); printed the interface help. No rows.
- `uv run fedcourts query --court scotus --disposition summary-reversal --era 2020s --limit 8` — stderr: `ranged corpus reads: 1154 GET(s), 302120960 byte(s)`; no rows shown in the output I captured.
- `uv run fedcourts query --court scotus --disposition summary-reversal --era 2020s --limit 5` (re-run to check) — stderr: `ranged corpus reads: 1118 GET(s), 292880384 byte(s)`; again no rows shown.
- No CourtListener MCP calls and no web searches.
- I also opened the pipeline's case summary `data/cases/scotus/73281042/summaries/2026-12-05.md` (a neutral docket summary, no forecast in it).
