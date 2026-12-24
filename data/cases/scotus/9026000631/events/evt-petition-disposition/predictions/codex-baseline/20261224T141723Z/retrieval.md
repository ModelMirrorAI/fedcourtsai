# Retrieval

- `uv run fedcourts paths --court scotus --docket 9026000631 --event evt-petition-disposition --role predictor` confirmed the case and event paths.
- `uv run fedcourts query --help` showed the structured filters and the merits restriction for caption searches.
- `uv run fedcourts query --court scotus --era 2020s --merits-judgment any --case-name McDonough --limit 5` returned merits rows including Rudisill (22-888) and George (21-234), both granted from the Federal Circuit. Used for docket context only.

      ranged corpus reads: 120 GET(s), 31457280 byte(s)

- Read the modern cert, circuit, relist, CVSG, amicus, Term and sal-v10 tables in `metrics/statpack.md` and pooled the prior fee classes from `metrics/statpack.json`.

## CourtListener MCP

1. Opinion search for Haines v. West in cafc, 1998-01-01 to 1999-01-01, returned one match, 154 F.3d 1298.
2. Opinion search for Crews v. McDonough in cafc, 2023-01-01 to 2024-01-01, returned two versions of the March 16 opinion.
3. `read_document(opinion_id=757715)` returned Haines in full, including the treatment of §§ 5109A and 5121.
4. `read_document(opinion_id=9383900)` returned Crews in full, addressing a new error claim and substitution.
5. Opinion search for Rusick v. Gibson in cafc, 2014-01-01 to 2015-01-01, returned one match, 760 F.3d 1342.
6. `read_document(opinion_id=2685298)` returned Rusick in full, including the limits of retroactivity for a survivor claiming accrued benefits.

## Web search

The websearch MCP call for `site:supremecourt.gov "Yvonne Crews" "McDonough" docket before:2024-03-01` (three results requested) was cancelled because interactive approval was unavailable in exec mode. It returned no search results.
