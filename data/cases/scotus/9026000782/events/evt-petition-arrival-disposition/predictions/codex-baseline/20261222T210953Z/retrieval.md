# Retrieval

I used the modern cert, origin, fee, salience, relist, CVSG and amicus tables in `metrics/statpack.md` and `metrics/statpack.json`. Local setup calls were `uv run fedcourts paths --court scotus --docket 9026000782 --event evt-petition-arrival-disposition --role predictor` (case and event paths) and `uv run fedcourts query --help` (filter syntax).

## Corpus

- `uv run fedcourts query --court scotus --docket-number 20-618` returned *Routten v. Routten*, denied December 14, 2020.
  `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-840` returned *International Partners for Ethical Care v. Ferguson*, granted June 29, 2026, with merits briefing recorded.
  `ranged corpus reads: 1 GET(s), 262144 byte(s)`

## Web search

`websearch.web_search` for `site:supremecourt.gov 25-840 International Partners for Ethical Care question presented standing` (limit 3) was cancelled because interactive approval was unavailable. No results.

## CourtListener MCP

Opinion searches used `search`, type `o`, limit 3, by case name and court.

- `Cox Broadcasting v. Cohn` (scotus) located the Court’s opinion at 420 U.S. 469, ID 9426016.
- `Troxel v. Granville` (scotus) returned the June 5, 2000 decision at 530 U.S. 57.
- `search_document` on 9426016 for `later review of the federal issue` (420 characters of context) returned two matches, including the third finality category.
- `Routten v. Routten` (nc) located the June 5, 2020 decision, No. 455A18, opinion 10485208.
- `Kowis v. Howard` (cal) returned 3 Cal. 4th 888. The opening of opinion 9539566 explains the effect of a summary denial on later appeals.
- `search_document` on 10485208 for `unfit` (440 characters of context) returned ten passages, including the holding on alternative findings for a denial of visitation.
