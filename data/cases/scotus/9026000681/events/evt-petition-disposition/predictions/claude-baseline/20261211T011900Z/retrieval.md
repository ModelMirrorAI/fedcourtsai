# Retrieval log

1. `uv run fedcourts query --help` — read the interface.
2. `uv run fedcourts query --court scotus --disposition gvr --era modern` — refused (usage error: unknown era token `modern`); no rows.
3. `uv run fedcourts query --court scotus --disposition gvr --limit 5` — returned 5 recent GVR priors (Anthony v. United States, Hackney v. United States, Jackson v. United States, Casarez v. Irigoyen Farms, Huffman v. United States). stderr: `ranged corpus reads: 36 GET(s), 9437184 byte(s)`. Not materially informative.
4. Read `metrics/statpack.md`, "Cert petitions by relist count (paid scored segment)".

No CourtListener MCP lookups and no web searches.
