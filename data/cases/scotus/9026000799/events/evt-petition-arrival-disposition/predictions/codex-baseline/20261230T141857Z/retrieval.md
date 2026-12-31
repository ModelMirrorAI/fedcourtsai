# Retrieval log

## Local and corpus sources

- `uv run fedcourts paths --court scotus --docket 9026000799 --event evt-petition-arrival-disposition --role predictor` resolved the case and event paths.
- `uv run fedcourts query --help` returned the structured filters and date options.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 3` returned Brumley (25-1360), GEO Group (25-828) and Pheasant (25-6911). These examples show denials after multiple distributions. I used no rate from this selected sample.
  `ranged corpus reads: 29 GET(s), 7405568 byte(s)`
- Read the committed `metrics/statpack.md` modern cert, circuit, paid segment, Term and sal-v10 tables. Used `metrics/statpack.json` for the prior Term fee classes and exact reached counts.

## CourtListener MCP

Opinion searches used `search` with type `o` and up to three results. IDs below identify the opinions used for passage searches.

1. SCOTUS, “Ashcroft v. Iqbal” returned the 2009 case, lead opinion 9435339.
2. SCOTUS, “Bell Atlantic v. Twombly” returned the 2007 case, lead opinion 9435068.
3. Third Circuit, “Doe v. Trustees of Princeton University”, docket 25-2014 returned no matches.
4. Eleventh Circuit, “Doe v. Samford University” returned the 2022 case, lead opinion 12109722.
5. Fourth Circuit, “Houck v. Substitute Trustee Services” returned the 2015 opinion 2813708.
6. Third Circuit, “Princeton”, docket 25-2014 returned John Doe v. Princeton University Trustees, July 21, 2026, opinion 11817786.
7. `search_document` for “alternative explanation” in 9435339, 9435068, 11817786, 12109722 and 2813708 found examples of contextual plausibility analysis, the Princeton footnote disagreeing with Samford, and the test reviewed in Houck.
8. `search_document` for “probability requirement” in 9435068, 9435339 and 2813708 found the distinction between plausibility and probability in both Supreme Court opinions and no exact match in Houck.
9. `search_document` for “more likely” in 2813708 found Houck’s rejection of the district court’s comparative test.
10. Third Circuit, “Premier Comp Solutions”, filed after January 1 and before December 31, 2020, returned Premier Comp Solutions LLC v. UPMC, opinion 11559319.
11. `search_document` for “good cause” in 11559319 confirmed the sequence of Rules 16 and 15 and the role of diligence.

No web searches.
