# Retrieval log

## Local references and corpus

Read the modern cert, circuit, paid relist, CVSG, amicus and salience tables in `metrics/statpack.md` and pooled the prior fee classes and high band from `metrics/statpack.json`.

- `uv run fedcourts paths --court scotus --docket 73281009 --event evt-petition-disposition --role predictor` resolved the case and event. No transfer line.
- `uv run fedcourts query --help` returned the filter documentation. No transfer line.
- `uv run fedcourts query --court scotus --merits-judgment any --case-name "Bost" --limit 2` returned *Bost* (24-568, four distributions, grant June 2, 2025, judgment January 14, 2026), consistent with Pennsylvania's example of election-case timing, and an unrelated Boston caption. `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 22-30` returned *Ritter v. Migliori*, one distribution and a GVR on October 11, 2022. `ranged corpus reads: 22 GET(s), 5767168 byte(s)`

## CourtListener MCP

Each search used opinion type and the case-name field. Document numbers below are opinion IDs.

| Call | Result |
| --- | --- |
| search, pa, Baxter, after 2025-01-01 | Four hits including the January 17, 2025 grant order, 10783412. |
| search, pa, Baxter, after 2025-09-01 | No results. |
| search, ca7, Tully v. Okeson | August 2023 merits decision, including 9556024. |
| search, ca7, Common Cause Indiana v. Lawson | October 23, 2020 decision at 978 F.3d 1036, a different opinion. |
| search, pa, Center for Coalfield Justice, after 2025-09-01 | No results under the full name. |
| search_document, 9556024, “bound” | The panel declined to treat its preliminary reasoning as binding. |
| search, pa, Coalfield, after 2025-09-01 | September 26, 2025 opinions including 343 A.3d 1178. |
| search, ca7, Common Cause Indiana, after 2020-10-01 and before 2020-10-20 | October 13 opinion at 977 F.3d 663 and court copy 4576228. |
| search_document, 4576228, “rational” | Absentee deadline and availability of in-person voting. |
| search_document, 12096225, “pre-canvass” | Inspection of the outer envelope distinguished from opening and tallying ballots. |
| search_document, 12096225, “we hold” | Protected interests and inaccurate ballot status notices. |
| search_document, 12096225, “readily available” | Withholding known information and distinction between provisional voting and correcting a ballot. |
| search_document, 10783412, “grant” | State constitutional question and possible effect on Act 77. |
| search, scotus, Crawford v. Marion, after 2008-01-01 and before 2008-12-31 | 553 U.S. 181, including opinions 9435229 and 9435230. |
| search_document, 9435229, 9435230, 9435231 and 9435232 together, “Burdick” | Passages on the test for reasonable restrictions. |
| search_document, 9435229 and 9435230 together, “balancing” | Lead opinion's approach and concurrence's disagreement. |
| search, scotus, Ritter v. Migliori | October 2022 order at 143 S. Ct. 297. |
| search_document, 12061793, “vacated” | Court directed dismissal for mootness. |
| search_document, 9435230, “deferential” | Concurrence's treatment of nonsevere burdens. |
| search, scotus, Ritter, after 2022-05-01 and before 2022-07-01 | No results for the earlier period. |

## Web search MCP

`site:pacourts.us "Baxter" "Philadelphia" 2026 mail date Free and Equal Elections Clause opinion December Pennsylvania Supreme Court` was cancelled because interactive approval was unavailable in exec mode. No results supplied.
