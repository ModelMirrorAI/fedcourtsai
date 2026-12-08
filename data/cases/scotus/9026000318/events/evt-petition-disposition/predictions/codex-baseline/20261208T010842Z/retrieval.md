I read the modern cert, circuit, paid relist, CVSG, amicus and salience tables in `metrics/statpack.md`. I used `uv run fedcourts paths --court scotus --docket 9026000318 --event evt-petition-disposition --role predictor` to locate the event and `uv run fedcourts query --help` to check the lookup syntax.

- `uv run fedcourts query --court scotus --citation "519 U.S. 278" --limit 2` returned no row for *General Motors Corp. v. Tracy*. The CLI reported sparse citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 24-1027 --limit 1` returned *Invenergy Thermal LLC v. Sixkiller*, denied October 6, 2025 after two distributions. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 22-601 --limit 1` returned *Lake v. NextEra*, with a March 6, 2023 invitation to the Solicitor General and a December 11, 2023 denial. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- Web search for `site:justice.gov "22-601" "Tracy" NextEra brief United States certiorari transmission Sixth Circuit` returned no results because the tool required interactive approval in the headless run.
- CourtListener opinion search for `519 U.S. 278` in `scotus` (*Tracy*) returned HTTP 504.
- CourtListener opinion search for `48 F.4th 306` in `ca5` (*NextEra*) returned HTTP 429.
- CourtListener opinion search for `126 F.4th 476` in `ca6` (*Energy Michigan*) returned HTTP 429.
- `uv run fedcourts query --court scotus --docket-number 95-1232 --limit 1` returned a historical row with an empty caption and no opinion text. `ranged corpus reads: 752 GET(s), 197066752 byte(s)`
