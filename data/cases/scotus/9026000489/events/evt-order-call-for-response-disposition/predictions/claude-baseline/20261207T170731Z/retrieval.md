# Retrieval log

- `uv run fedcourts query --court scotus --disposition granted --era roberts` — rejected: unknown era token (usage error); no rows.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`. Returned five recent granted petitions, none on sign regulation or the First Amendment; not used.
- Read `metrics/statpack.md`, "Segment base rate by salience band (sal-v10)".
- No CourtListener MCP calls and no web searches.
