# Retrieval Log (`scotus/9026000633`, `evt-petition-disposition`)

Mode: `forward` (`snapshot_date: 2027-01-01`). No lookup of this case's own disposition or any external forecast was attempted.

## Corpus CLI Calls (`fedcourts`)

1. `uv run fedcourts paths --court scotus --docket 9026000633 --event evt-petition-disposition --role predictor`
   - Transfer line: none (path-resolution command).
   - Returned: resolved case/event paths (`scotus/9026000633`, `corpus/corpus.db`, `event.yaml`).

2. `uv run fedcourts query --help`
   - Transfer line: none (CLI help text).
   - Returned: usage documentation for `fedcourts query`.

3. `uv run fedcourts query --court scotus --era 2020s --merits-judgment any --case-name "University of Maryland" --limit 5`
   - Transfer line: `ranged corpus reads: 119 GET(s), 31195136 byte(s)`
   - Returned: 1 row — `scotus/73215956`, *T. M. v. University of Maryland Medical System Corporation, et al.*, No. 25-197 (`date_cert_granted: "2025-12-05"`, `merits_decided: "2026-06-18"`, `merits_judgment: "affirmed"`), confirming the Court's recent OT2025 *Rooker-Feldman* merits decision cited by the district court and petitioner.

4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Transfer line: `ranged corpus reads: 10 GET(s), 2424832 byte(s)`
   - Returned: 10 recent 2020s denied SCOTUS rows (OT2026 applications and petitions) as cohort priors.

5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 37 GET(s), 9502720 byte(s)`
   - Returned: 10 recent 2020s granted SCOTUS rows (OT2026 cert grants and applications, including No. 26-96 *Department of the Interior v. Shoshone-Bannock Tribes*) as cohort priors showing representation, amicus activity, and relist counts typical of grants.

6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --originating-court ca7 --limit 10`
   - Transfer line: none (CLI option error: `No such option: --originating-court`).
   - Returned: CLI flag listing confirming `--originating-court` is not a filter flag on `fedcourts query` (originating-circuit base rates read from `metrics/statpack.md` instead).

7. `uv run fedcourts query --court scotus --docket-number 26-418 --include-open`
   - Transfer line: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Returned: 1 row — `scotus/9026000418`, *Mathiew Rae Fox v. Sarah Ann Fox*, No. 26-418 (petitioner's related OT2026 petition noted in Petition p. iii n.1, arising from Court of Appeals of Wisconsin, District II, No. 2025AP2229), showing `date_filed: "2026-09-25"`, `distributed_for_conference: "2026-12-04"`, `distribution_count: 1`, `disposition: "denied"`, `date_cert_denied: "2026-12-07"`.

## CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="University of Maryland Medical System", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "syllabus"], num_results=5)`
   - Returned (`query_id: e96b029e`, `count: 2`): *T. M. v. University of Maryland Medical System Corporation*, `146 S. Ct. 878` (cert grant order, `dateFiled: 2025-12-05`, `cluster_id: 11076866`), and *Faresha Sims v. University of Maryland Medical System Corporation*, `145 S. Ct. 569` (`dateFiled: 2024-11-18`, `cluster_id: 11152183`).

2. `mcp_courtlistener_search(type="o", court="ca7", case_name="Gilbank v. Wood County", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"], num_results=5)`
   - Returned (`query_id: 9f22ba55`, `count: 4`): Seventh Circuit en banc decision *Michelle Gilbank v. Wood County Department of Human Services*, `111 F.4th 754` (`dateFiled: 2024-08-01`, `cluster_id: 10027928`), plus related Seventh Circuit entries.

3. `mcp_courtlistener_search(type="o", court="scotus", citation="146 S. Ct. 1739", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "syllabus"], num_results=5)`
   - Returned: HTTP 429 rate-limit error (`Request was throttled. Rate limit exceeded: 25/min. Expected available in 5 seconds.`).

4. `mcp_courtlistener_search_document(opinion_id=11611494, query="claim by claim")`
   - Returned: HTTP 429 rate-limit error (`Request was throttled. Rate limit exceeded: 25/min. Expected available in 5 seconds.`).

5. `mcp_courtlistener_search(type="o", court="scotus", citation="146 S. Ct. 1739", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "syllabus"], num_results=5)` (retry after cooldown)
   - Returned (`query_id: 05c76feb`, `count: 1`): *Portuondo v. Agard*, `529 U.S. 61`, `146 L. Ed. 2d 47` (`dateFiled: 2000-03-06`); confirmed `146 S. Ct. 1739` is not indexed under that parallel S. Ct. string in CourtListener search, while `petition.txt` and `appendix.txt` (10a–11a, 23a) quote the holding of *T.M.*, 608 U.S. 668, 146 S. Ct. 1739 (2026), directly.

## Web Searches

- None attempted.
