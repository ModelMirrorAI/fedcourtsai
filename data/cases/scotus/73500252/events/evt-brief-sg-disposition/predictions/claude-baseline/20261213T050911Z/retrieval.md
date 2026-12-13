# Retrieval log

Beyond the provisioned inputs (snapshot, context.json, documents/, related/25-1313.json, same-question.json) and the committed `metrics/statpack.md`:

1. `uv run fedcourts query --court scotus --disposition gvr --era modern` — usage error (unknown era `modern`); printed the interface help. No rows.
2. `uv run fedcourts query --court scotus --docket-number 25-1004 --include-open` — returned the *Citizens Bank, N.A. v. Conti* row (cert denied 2026-04-20; distribution_count 2). `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
3. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 3` — three recent GVR rows (federal criminal petitions, 2026-12-07), not relevant to this case; used only as a shape check. `ranged corpus reads: 30 GET(s), 7667712 byte(s)`

No CourtListener MCP lookups and no web searches were made.
