- Read the cert disposition, Sixth Circuit, paid-petition relist, Solicitor General, amicus and salience tables in `metrics/statpack.md`. Checked the prior-Term private-petitioner floors in `metrics/statpack.json`. An initial jq inspection assumed the alternate versions were keyed by name and returned a type error. Reading the alternate-version array yielded the matching sal-v10 rows.
- Ran `uv run fedcourts paths --court scotus --docket 9026000501 --event evt-petition-disposition --role predictor`. The default uv cache was read-only. Retrying with a writable temporary cache and environment sync disabled resolved the case and event paths.
- Ran `uv run fedcourts query --help` to check the docket-number filter.
- Ran `uv run fedcourts query --court scotus --docket-number 23-50 --limit 1`. The corpus returned *Chiaverini v. City of Napoleon*, a Sixth Circuit case granted review and vacated in June 2024. The row had no opinion body. I used the parties' briefs for the holding.

```text
ranged corpus reads: 21 GET(s), 5505024 byte(s)
```
