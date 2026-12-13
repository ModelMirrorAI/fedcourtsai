# Retrieval

- `uv run fedcourts query --court scotus --era modern --disposition denied` — usage error (unknown era token); printed the interface help.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 3` — `ranged corpus reads: 8 GET(s), 1900544 byte(s)`; three generic denied rows (Crain v. Comerford twice, Brannberg v. Sterling Rach), not specific to this case.
- Read `metrics/statpack.md` relist-count cut (paid scored segment).
- No CourtListener MCP lookups and no web searches.
