# Retrieval

I used the staged record and the committed metrics/statpack.md and metrics/statpack.json merits, vote and authorship data. I checked the methodology in metrics/README.md and the October boundary in the project’s cli.py and supremecourt.py.

## Corpus

- `uv run fedcourts paths --court scotus --docket 73281619 --event evt-brief-judgment --role predictor` resolved the event path. No transfer line.
- `uv run fedcourts query --help` returned the filter and output documentation. No transfer line.
- `uv run fedcourts query --court scotus --docket-number 23-1197` returned Landor, affirmed June 23, 2026. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 21-5592` returned Ramirez, reversed March 24, 2022. `ranged corpus reads: 1 GET(s), 262144 byte(s)`

## CourtListener MCP and web

CourtListener searches used opinion type and up to three results. Each numbered entry records one call. Document entries identify the opinion ID and the portion reviewed.

1. `search` scotus, Ramirez v. Collier. Found 21-5592 and Roberts’s lead opinion.
2. `search` scotus, Landor. Found 23-1197 and Gorsuch’s lead opinion.
3. `search` scotus, Holt v. Hobbs. Found 13-6827 and Alito’s lead opinion.
4. `read_document` 12033662. Ramirez on conceded substantiality, strict scrutiny and preliminary relief.
5. `read_document` 11555944. Landor on consent and individual liability under spending legislation.
6. `read_document` 9805717. Holt on the particular religious exercise and other practices.
7. `search` ca6, Livingston Christian Schools. Found 16-2060.
8. `search` ca6, Catholic Healthcare International. No match.
9. `search` ca6, Catholic Healthcare. Found 23-1060 under an abbreviated name.
10. `read_document` 4174045. Livingston on feasible relocation, self-imposed barriers and the school's mission.
11. Websearch MCP `web_search` for `Park Hills Kentucky zoning ordinance 4.05 "arterial" religious 600 traffic study 2026 site:parkhillsky.net OR site:pdskc.org`. Cancelled because interactive approval was unavailable in exec mode. No results.
12. `read_document` 11599907. Catholic Healthcare on delay, expense and notice of the permit process.
13. `search` scotus, Murphy v. Collier, May 1–31, 2019. No match.
14. `search` scotus, Dunn v. Smith, February 1–28, 2021. Returned a short order in 20A129, without the concurrence sought.
15. `search` scotus, Burwell v. Hobby Lobby, June 29–July 2, 2014. Found the combined opinion in 13-354.
16. `search` scotus, Murphy, docket 18A985. Found the March 28 order record with the May writings.
17. `search` scotus, Smith, docket 20A128. No match.
18. `read_document` 2681317. Hobby Lobby on dropping insurance and judicial assessment of sincere beliefs.
19. `read_document` 9226025. Murphy, including Alito’s discussion of religiously indistinguishable alternatives.
20. `search` scotus, Apache Stronghold. Returned the rehearing denial only. No reliance on that order.
21. `search` ca3, Anash. Found the July 30, 2026 Kingston decision, 25-1097.
22. `read_document` 11557561. Anash on interference with religious use of otherwise available property.
