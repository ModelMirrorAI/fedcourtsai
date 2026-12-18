# Retrieval beyond the case record

## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9026000765 --event evt-petition-arrival-disposition --role predictor` confirmed the case and event paths. `uv run fedcourts query --help` listed the filters. Neither printed a transfer line.
- Read `metrics/statpack.md` for modern cert, circuit, relist, CVSG, amicus, capital, salience and Term tables. Checked `metrics/statpack.json` for exact prior-Term fee and reached counts.
- `uv run fedcourts query --court scotus --citation '390 U.S. 414' --limit 1` returned no match and warned of sparse citation coverage.  
  `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 15-649 --limit 1` sought the bankruptcy precedent cited in the panel's footnote 5. The row showed Third Circuit origin but no caption, disposition or opinion.  
  `ranged corpus reads: 773 GET(s), 202637312 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 4` returned Brumley, GEO Group, Pheasant and Keller. All had multiple distributions. None supplied a close comparison, and the selection on denial precludes estimating a rate.  
  `ranged corpus reads: 3 GET(s), 786432 byte(s)`

## CourtListener MCP

1. `search` for opinions in scotus by citation 390 U.S. 414, limit 1, located *TMT Trailer Ferry v. Anderson*, combined opinion 107642.
2. `search_document` on opinion 107642 for “independent judgment” with 1,100 characters of context returned three matches, including the settlement standard and the distinction between inadequate explanation and inadequate evidence.
3. `search` for opinions in ca3 by citation 91 F.3d 389, limit 1, located *In re Martin*, opinion 723754.
4. `search_document` on opinion 723754 for “probability of success” with 900 characters of context returned two matches covering the four factors and their application to an already obtained verdict.

No web searches.
