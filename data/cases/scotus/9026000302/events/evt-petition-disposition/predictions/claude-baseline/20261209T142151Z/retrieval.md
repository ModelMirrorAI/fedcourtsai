# Retrieval log

- Read `metrics/statpack.md` (relist-count cut, paid scored segment).
- `uv run fedcourts query --help` — printed usage.
- `uv run fedcourts query --court scotus --disposition denied --era roberts --limit 5` — rejected: unknown era token (usage error; no data returned).
- `uv run fedcourts query --court scotus --docket-number 25-1411 --limit 3` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned Isaacson v. Moses: denied 2026-11-09, distribution_count 2, Chamber of Commerce counsel listed as "other" (amicus).
- `uv run fedcourts query --court scotus --docket-number 24-259 --limit 3` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`. Returned Isaacson v. Meta Platforms: same petitioner, prior petition (denied per same-question.json and the BIO).
- No CourtListener MCP calls and no web searches.
