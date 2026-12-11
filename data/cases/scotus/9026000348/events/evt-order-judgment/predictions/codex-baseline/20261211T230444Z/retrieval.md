I used the merits and per-Justice sections of `metrics/statpack.md` and their underlying prior-Term counts in `metrics/statpack.json`.

- `uv run fedcourts paths --court scotus --docket 9026000348 --event evt-order-judgment --role predictor` returned the case and event paths.
- `uv run fedcourts query --help` returned the filter syntax.
- `uv run fedcourts query --court scotus --citation '580 U.S. 288' --limit 1` returned no prior and reported sparse reporter-citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`

CourtListener MCP lookups, including empty results, follow.

1. `search` for SCOTUS, citation `580 U.S. 288`, case name `SW General` returned no match.
2. `search` for the Federal Circuit, citation `35 F.4th 1328`, case name `Arthrex` returned opinion 11870255.
3. `search` for the Ninth Circuit, docket `25-6214`, filed after August 16 and before August 18, 2026, returned no match.
4. `search` for SCOTUS docket `15-1251`, filed after March 19 and before March 23, 2017, located *SW General*, including combined opinion 4154238.
5. `search` for the Ninth Circuit, citation `187 F.4th 1198`, case name `Jackson` returned no match.
6. `read_document` on 11870255 returned a no-text response for that copy of *Arthrex*.
7. `read_document` on 4154238, chunks 0–2 of size 7,800, returned the syllabus and opening of the Roberts opinion on the FVRA’s restrictions on nominees.
8. `search` for the Federal Circuit, docket `2018-2140`, filed after May 26 and before May 28, 2022, returned no match.
9. `search` for the Ninth Circuit with query `"Chattah"` over the August 2026 dates above located combined opinion 11419516 indexed under co-defendant Salazar Del Real.
10. `search` for the Federal Circuit with query `"Arthrex" "Vacancies"` over the May 2022 dates above returned two copies, including combined opinion 6346492.
11. `read_document` on 11419516, chunks 0–2 of size 6,400, confirmed the *Jackson* caption, the two statutory holdings and Chattah’s disqualification. The defendants’ cross-appeals concerning their indictments were dismissed for lack of jurisdiction.
12. `search_document` on 6346492 for `exclusive`, snippet size 350, returned nine passages addressing the patent-office directive and the FVRA.
13. `read_document` on 4154238, chunks 7–9 of size 7,800, returned the statutory appendix and Justice Thomas’s discussion of temporary appointments to principal offices.
14. `read_document` on 6346492, chunks 2–3 of size 9,500, returned the Federal Circuit’s analysis of §§ 3347 and 3348 and of delegable rehearing authority.
