# Retrieval log

- `uv run fedcourts query --help` — read the filter surface.
- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5` — rejected: `Unknown era 'modern'` (era is a decade token).
- `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 5` — returned 5 recent denied SCOTUS rows (Gupta v. Walt Disney Co.; Fang v. Ma; In re Dependency of M.R.; Rynn v. Jennings; Pidge v. Healey). stderr: `ranged corpus reads: 5 GET(s), 1114112 byte(s)`. Generic priors; did not move the estimate.
- `metrics/statpack.md` — read the "Segment base rate by salience band (sal-v10)" table and the baseline-band disposition row.
- No CourtListener MCP call and no web search: the decision below was provisioned, the petition claims no circuit split and rests on no precedent whose text would change the forecast.
