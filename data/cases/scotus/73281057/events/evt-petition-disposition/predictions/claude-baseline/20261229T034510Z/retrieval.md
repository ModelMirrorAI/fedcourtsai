# Retrieval log

- Read committed `metrics/statpack.md` (salience band table, relist cut, CVSG cut).
- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused: unknown era token; usage printed.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` — returned recent granted petitions (generic; not used). stderr: `ranged corpus reads: 48 GET(s), 12386304 byte(s)`.
- No CourtListener MCP call and no web search: the forecast rests on the provisioned SG invited brief, the supplemental briefs and the docket, and both the SG and respondent agree there is no square circuit split, so no precedent lookup would have moved the number.
