# Retrieval log

## Corpus (`uv run fedcourts query`)
- `--court scotus --docket-number 25-238` (Viramontes/Khaya v. Cook County): row returned. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `--court scotus --docket-number 25-566` (Grant v. Higgins): granted 2026-06-30, 17 distributions. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `--court scotus --docket-number 25-198` (Duncan v. Bonta): pending, 23 distributions. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `--court scotus --docket-number 25-153` (Gator's Custom Guns v. Washington): pending, 23 distributions. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `--court scotus --docket-number 25-421` (NAGR v. Lamont): pending, 18 distributions. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `--court scotus --disposition granted --era 2020s`: recent granted rows, none on point; not used. `ranged corpus reads: 42 GET(s), 11010048 byte(s)`
- `uv run fedcourts query --help` read first.

## Base rates
- `metrics/statpack.md`, "The merits docket (granted cases)" and "Per-Justice merits votes (complete lineups)".

## Web search (`websearch` MCP), 5 searches
1. Grant of the New Jersey magazine petition: returned pre-grant trackers and coverage of the petition and the hold request; nothing on the grant itself.
2. Viramontes v. Cook County oral argument: summaries of the December 2, 2026 argument.
3. Supreme Court / Duncan v. Bonta / December 16: Duncan background and relist history; one result was a forecasting-site question on whether Duncan would be granted (different case; not opened, not used).
4. Khaya v. Cook County argument analysis: further argument summaries (NRA-ILA, law-firm and news pieces).
5. Grant limited to question 2: nothing new; background on the Third Circuit ruling and stay.

## CourtListener MCP
- No calls.
