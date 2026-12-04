# Retrieval log

Beyond the provisioned inputs and `metrics/statpack.md`:

1. `uv run fedcourts query --help` (twice, plus one failed attempt to list flags that printed nothing because of colour codes).
2. `uv run fedcourts query --court scotus --docket-number 25-6623` (run twice): returned *Hamed Kian v. Florida*, granted 2026-06-15, merits brief filed 2026-09-28, undecided. `ranged corpus reads: 21 GET(s), 5505024 byte(s)` on the first run.
3. `uv run fedcourts query --court scotus --era 2020s --include-open --limit 3000`: refused (limit must be 500 or less); no rows.
4. `uv run fedcourts query --court scotus --era 2020s --disposition {denied,granted,gvr} --include-open --limit 500` (three calls), filtered locally for petitions from the Court of Appeals for the Armed Forces: 1,393 rows, one match (No. 26-434, *Allen v. United States*, denied 2026-11-09, one distribution). `ranged corpus reads: 39 GET(s), 10223616 byte(s)`; `252 GET(s), 66060288 byte(s)`; `1141 GET(s), 298975232 byte(s)`.

No CourtListener MCP calls and no web searches.
