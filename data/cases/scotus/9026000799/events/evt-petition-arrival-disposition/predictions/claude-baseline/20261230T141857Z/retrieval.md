# Retrieval log

- `metrics/statpack.md` — salience-band tables (sal-v10), baseline band reached rates.
- `uv run fedcourts query --court scotus --era modern --disposition granted --limit 3` — usage error (era takes a decade); printed help.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 3` — returned three recent denied rows (Gupta v. Walt Disney Co.; Fang v. Ma; In re Dependency of M.R.), none informative for this case. `ranged corpus reads: 5 GET(s), 1114112 byte(s)`
- No CourtListener call: the decision below was provisioned and is a nonprecedential, fact-bound ruling; the forecast rests on posture rather than on any precedent or claimed split that needed reading.
- No web search.
