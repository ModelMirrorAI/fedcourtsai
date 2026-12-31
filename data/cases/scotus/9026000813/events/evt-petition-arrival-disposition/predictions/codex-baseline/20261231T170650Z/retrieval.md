# Retrieval record

I read the committed `metrics/statpack.md` cert tables and pooled the prior Term fee classes and sal-v10 baseline counts from `metrics/statpack.json`. Local setup included `uv run fedcourts paths --court scotus --docket 9026000813 --event evt-petition-arrival-disposition --role predictor` and `uv run fedcourts query --help`.

## Corpus

1. `uv run fedcourts query --court scotus --era 2020s --merits-judgment any --case-name Hemani --limit 2` returned No. 24-1234, granted October 20, 2025 and affirmed June 18, 2026. No opinion body on that row.

   `ranged corpus reads: 120 GET(s), 31457280 byte(s)`

2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 100` returned 100 rows. I screened recent grants by date and caption for a possible lead case. No confirmed match.

   `ranged corpus reads: 91 GET(s), 23658496 byte(s)`

3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 45` returned recent grants. I checked the originating dockets and parties for Jackson (26-304), Abrams (25-1236), Berry (25-7026) and Wassily (25-842). These fields did not establish a shared question.

   `ranged corpus reads: 61 GET(s), 15794176 byte(s)`

## Web search

One websearch attempt for `site:supremecourt.gov "Hembree" "922(g)(1)" petition 2026 docket` was cancelled because interactive approval was unavailable in exec mode. No results received.

## CourtListener MCP

Each search below used the opinions collection. Dates are the filed-after filters. Reads are separate calls to read_document by opinion ID.

| Call | Search or read | Result |
| --- | --- | --- |
| 1 | United States v. Williams, ca6, 2024-08-01, `"dangerous" AND "922(g)(1)"` | No matches |
| 2 | United States v. Williams, ca6, 2024-08-01, Bruen | Two versions of Erick Williams dated August 23, 2024 |
| 3 | Medina v. Whitaker, cadc, 2018-01-01 | 913 F.3d 152 |
| 4 | United States v. Williams, ca6, 2024-08-01, Bruen, repeated to extract opinion IDs | Lead opinion 12076188 |
| 5 | United States v. Hembree, ca5, 2025-01-01, Bruen | 165 F.4th 909 |
| 6 | United States v. Richardson, cadc, 2026-07-31, Medina | No. 24-3151, August 21, 2026 |
| 7 | United States v. Devonte Devon Jackson, all courts, 2024-01-01 | No matches |
| 8 | 12076188, Williams | Individual dangerousness inquiry, conviction affirmed. Discusses prior remands after Rahimi. |
| 9 | 11963210, Hembree | Simple possession as sole predicate, conviction reversed |
| 10 | 11422182, Richardson | Narrow ruling on continued supervision, treats Griffith as nonbinding |
| 11 | 4360209, Medina | Historical analysis, fraud conviction outside possible minor-offense exception |
| 12 | Hembree, ca5, 2026-01-28 | No later opinion returned |
| 13 | United States v. Kimble, ca5, 2025-01-01, Bruen | 142 F.4th 308 |
| 14 | United States v. Jackson, ca8, 2024-08-01, "felony-by-felony" | Edell Jackson panel decision and rehearing dissent |
| 15 | United States v. Hemani, scotus, 2026-01-01 | Two versions dated June 18, 2026 |
| 16 | 11826599, Kimble | Drug trafficking case discussing predicates involving theft or violence |
| 17 | 11667436, Jackson | Rejects need for felony-by-felony litigation |
| 18 | 12141054, Hemani preliminary print | No text available |
| 19 | 11344434, Hemani slip opinion | No text available |
| 20 | United States v. Rahimi, scotus, 2024-06-01 | Three versions including separate opinion records |
| 21 | NYSRPA v. Bruen, scotus, 2022-06-01 | HTTP 429 rate limit |
| 22 | 11551171, Rahimi | Majority upholds temporary disarmament on a judicial threat finding and rejects irresponsibility alone |
| 23 | New York State Rifle & Pistol Association v. Bruen, scotus, 2022-06-01 | No matches |
