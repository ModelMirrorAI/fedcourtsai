# Retrieval log

- `uv run fedcourts query --court scotus --disposition denied --era modern` — usage error (unknown era token); printed help, no rows.
- `uv run fedcourts query --docket-number 26-418` — usage error (needs `--court`); no rows.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` — returned recent granted priors (government-petitioner and counseled cases; none comparable). Re-run with `--limit 1` to capture the transfer line: `ranged corpus reads: 2 GET(s), 327680 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 26-418 --include-open` — the petitioner's related petition named in this petition's related-proceedings note (Fox v. Fox): denied 2026-12-07 after one distribution. `ranged corpus reads: 18 GET(s), 4718592 byte(s)`.
- `metrics/statpack.md` — read the paid scored-segment relist-count cut and the baseline band row.

No CourtListener MCP call and no web search: the forecast turns on posture (pro se cert before judgment, an apparently untimely appeal, no response), which the provisioned record answers; no precedent or split reading would change it.
