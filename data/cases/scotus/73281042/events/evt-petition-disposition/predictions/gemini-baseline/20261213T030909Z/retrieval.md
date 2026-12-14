# Retrieval Log

All lookups performed beyond the provisioned inputs (`data/cases/scotus/73281042/record/`, `.github/prompts/predict.md`, `schemas/*.json`, `data/cases/scotus/73281042/events/evt-petition-disposition/event.yaml`, and `metrics/statpack.md`) are logged below in chronological order, including failed or exploratory CLI calls.

## 1. Local Corpus CLI (`fedcourts`) Lookups

1. `uv run fedcourts paths --court "scotus" --docket "73281042" --event "evt-petition-disposition" --role predictor`
   - Returned path summary (`case_id: scotus/73281042`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/73281042/events/evt-petition-disposition/event.yaml`, `outcome: (evaluator-only)`). Checked `$DECIDED_BEFORE` (`<unset>`, forward mode).
2. `uv run fedcourts corpus schema`
   - Failed (`Exit Code: 2`, `No such command 'corpus'`).
3. `uv run fedcourts --help`
   - Listed CLI subcommands (`query`, `stats`, `corpus-info`, `validate`, etc.).
4. `uv run fedcourts query --help && uv run fedcourts stats --help && uv run fedcourts corpus-info`
   - `query --help` and `stats --help` returned usage text; `corpus-info` failed (`ValueError: the service backend has no client-side connection; fedcourts query and open-events forward to the corpus query service`).
5. `uv run fedcourts query --court scotus --docket-number 25-180`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned 1 row: `scotus/72003633`, *John Doe v. Dynamic Physical Therapy, LLC, et al.* (`disposition: "granted"`, `date_cert_granted: "2025-12-08"`, `merits_decided: "2025-12-08"`, `merits_judgment: "reversed"`), cited in Petitioner's Supplemental Brief as a recent state-court summary reversal.
6. `uv run fedcourts query --court scotus --disposition summary_reversal --limit 20`
   - Failed (`Exit Code: 2`, `Unknown disposition 'summary_reversal'; choose one of: granted, denied, granted-in-part, gvr, summary-reversal, dismissed, withdrawn, other`).
7. `uv run fedcourts query --court scotus --disposition summary-reversal --limit 30`
   - `ranged corpus reads: 1151 GET(s), 301334528 byte(s)`
   - Returned 0 rows (confirming summary reversals are stored under `disposition: "granted"` with same-day merits decision / route metadata rather than `disposition: "summary-reversal"`).
8. `uv run fedcourts query --court scotus --disposition granted --limit 40`
   - `ranged corpus reads: 35 GET(s), 9175040 byte(s)`
   - Returned the 40 most recent granted SCOTUS cert rows through December 11, 2026.
9. `uv run fedcourts query --court scotus --disposition denied --limit 40`
   - `ranged corpus reads: 2 GET(s), 327680 byte(s)`
   - Returned the 40 most recent denied SCOTUS cert rows.
10. `uv run fedcourts query --court scotus --docket-number 23-217`
    - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
    - Returned 1 row: `scotus/69345060`, *E.M.D. Sales, Inc., et al. v. Faustino Sanchez Carrera, et al.* (`cvsg_date: "2023-12-11"`, `disposition: "granted"`, `date_cert_granted: "2024-06-17"`), cited in Petitioner's Supplemental Brief as a CVSG case where the SG urged summary reversal (and opposed plenary review) and the Court granted plenary review.
11. `uv run fedcourts query --court scotus --era 2020s --limit 1500`
    - Failed (`Exit Code: 2`, `Invalid value for '--limit': 1500 is not in the range 1<=x<=500`).
12. *(Attempted Python wrapper script with escaped quotes)*
    - Failed prior to invoking `fedcourts` (`SyntaxError` in inline Python string).
13. `uv run fedcourts query --court scotus --era 2020s --limit 500`
    - `ranged corpus reads: 12 GET(s), 3145728 byte(s)`
    - Returned 500 most recent resolved 2020s SCOTUS cert rows (oldest `date_filed = 2025-09-17`), containing 3 resolved CVSG petitions: `25-828` (*The GEO Group, Inc. v. Nwauzor*, `denied`), `25-944` (*Robinhood Markets, Inc. v. Sodha*, `granted` `2026-11-13`), and `25-442` (*Roybal v. Griffith*, `gvr` `2026-11-09`).
14. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 500`
    - `ranged corpus reads: 256 GET(s), 67108864 byte(s)`
    - Returned 500 granted 2020s SCOTUS rows, including 28 CVSG grants (none decided by same-day summary reversal).
15. Four windowed `fedcourts query` calls (`--court scotus --era 2020s --limit 500`) across cutoffs `None`, `--decided-before 2026-06-01`, `--decided-before 2026-01-01`, and `--decided-before 2025-06-01`:
    - Uncut window: `ranged corpus reads: 34 GET(s), 8716288 byte(s)`
    - `--decided-before 2026-06-01`: `ranged corpus reads: 36 GET(s), 9437184 byte(s)`
    - `--decided-before 2026-01-01`: `ranged corpus reads: 59 GET(s), 15269888 byte(s)`
    - `--decided-before 2025-06-01`: `ranged corpus reads: 101 GET(s), 26279936 byte(s)`
    - Yielded 2,000 deduplicated resolved rows including 7 CVSG dispositions (`2` `granted`, `2` `gvr`, `3` `denied`).
16. Nine individual `--court scotus --docket-number <N>` lookups to check terminal `distribution_count` on recent OT2024–OT2026 CVSG dockets:
    - `25-944`: `ranged corpus reads: 22 GET(s), 5767168 byte(s)` (`granted`, `distribution_count: 3`)
    - `25-828`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (`denied`, `distribution_count: 4`)
    - `25-442`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (`gvr`, `distribution_count: 3`)
    - `25-183`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (`granted`, `distribution_count: 4`)
    - `25-159`: `ranged corpus reads: 0 GET(s), 0 byte(s)` (`granted`, `distribution_count: 4`)
    - `24-1016`: `ranged corpus reads: 0 GET(s), 0 byte(s)` (`granted`, `distribution_count: 3`)
    - `24-1001`: `ranged corpus reads: 0 GET(s), 0 byte(s)` (`denied`, `distribution_count: 3`)
    - `24-1068`: `ranged corpus reads: 0 GET(s), 0 byte(s)` (`granted`, `distribution_count: 3`)
    - `24-889`: `ranged corpus reads: 0 GET(s), 0 byte(s)` (`granted`, `distribution_count: 3`)

## 2. CourtListener MCP (`mcp_courtlistener_*`) Lookups

1. `search(type="o", case_name="Fearless Fund", fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions"], num_results=5)`
   - Returned 1 cluster: *American Alliance for Equal Rights v. Fearless Fund Management, LLC*, 103 F.4th 765 (11th Cir. 2024) (`cluster_id: 9509828`).
2. `search(type="o", court="scotus", filed_after="2025-10-01", q='"First Choice" OR "summary reversal" OR "expressive association" OR "Dale"', fields=["caseName", "citation", "dateFiled", "cluster_id", "docketNumber"], num_results=20)`
   - Returned 21 matches, including *First Choice Women's Resource Centers, Inc. v. Jennifer Davenport*, 146 S. Ct. 1114 (2026) (`cluster_id: 11074618`, No. 24-781, decided Apr. 29, 2026), cited in Respondent's Supplemental Brief.
3. `search(type="o", filed_after="2025-01-01", q='"Progressive Preferred" OR "National Association of Diversity Officers"', fields=["caseName", "citation", "court", "dateFiled", "cluster_id"], num_results=10)`
   - Returned 31 matches, including *Natl. Assoc. of Diversity Officers in Higher Edu. v. Donald Trump* (`cluster_id: 10785644`, 4th Cir. Feb. 6, 2026, 167 F.4th 86) and *Nathan Roberts v. Progressive Preferred Ins. Co.*, 167 F.4th 955 (`cluster_id: 10799900`) and 176 F.4th 516 (`cluster_id: 10861406`) (6th Cir. 2026).
4. `get_endpoint_item(endpoint_id="clusters", item_id=11074618, fields=["id", "case_name", "date_filed", "sub_opinions", "judges"])`
   - Returned cluster metadata for *First Choice Women's Resource Centers, Inc. v. Davenport* (Gorsuch, J.; `opinion_id: 11547551`).
5. `search_document(opinion_id=11547551, query="expressive association")`
   - Returned 0 matches (`total_chars: 87443`).
6. `get_endpoint_item(endpoint_id="clusters", item_id=10785644, fields=["id", "case_name", "date_filed", "sub_opinions"])`
   - Returned sub-opinion IDs (`11556013`, `11556014`, `11556015`, `11252285`) for *NADOHE v. Trump* (4th Cir. 2026).
7. `get_endpoint_item(endpoint_id="clusters", item_id=10799900, fields=["id", "case_name", "date_filed", "sub_opinions"])`
   - Returned sub-opinion IDs (`11632485`, `11632486`, `11266576`) for *Roberts v. Progressive Preferred Ins. Co.* (6th Cir. Feb. 24, 2026).
8. `search_document(opinion_id=11547551, query="standing")`
   - Returned 11 snippets in *First Choice Women's Resource Centers, Inc. v. Davenport* confirming the decision addressed Article III pre-enforcement/subpoena standing for a First Amendment associative chill claim.
9. `search_document(opinion_id=[11556013, 11252285], query="Boy Scouts")`
   - Returned 0 matches in `11556013` and `"No text is available for this document"` for `11252285`.
10. `search_document(opinion_id=11556013, query="First Amendment")`
    - Returned 14 snippets in *NADOHE v. Trump* (4th Cir. 2026) addressing First Amendment challenges to federal anti-DEI executive order provisions and distinguishing unlawful discrimination from protected speech.
11. `search_document(opinion_id=[11632485, 11632486], query="Fearless Fund")`
    - Returned 0 matches.
12. `search_document(opinion_id=[11632485, 11632486], query="First Amendment")`
    - Returned 0 matches (confirming the panel decision turned on standing rather than First Amendment merits).
13. `get_endpoint_item(endpoint_id="clusters", item_id=10861406, fields=["id", "case_name", "date_filed", "sub_opinions"])`
    - Returned sub-opinion IDs (`11582389`, `11582390`, `11582391`, `11328830`) for the May 19, 2026 Sixth Circuit en banc rehearing denial in *Roberts v. Progressive Preferred Ins. Co.*
14. `search_document(opinion_id=[11582389, 11582390, 11582391], query="First Amendment")`
    - Returned 0 matches.

## 3. Web Search MCP (`mcp_websearch_web_search`) Lookups

1. `web_search(query='"Saadeh" "New Jersey State Bar Association" "Solicitor General" OR "25-1002"', max_results=8)`
   - Returned SCOTUSblog case page (`saadeh-v-n-j-state-bar-assn`), `supremecourt.gov` docket HTML for `25-1002`, and Supreme Court PDF links for the Supplemental Briefs and CVSG brief (`20261124144511501_Saadeh_final.pdf`). Confirmed the case remains pending and undecided.
2. `web_search(query='"25-1002" "Saadeh" "summary reversal" OR "plenary review" OR "Solicitor General"', max_results=8)`
   - Returned snippets from Petitioner's Supplemental Brief, Reply Brief, and the United States' CVSG brief (`Saadeh_final.pdf`) confirming counsel block and filing details.
3. `web_search(query='"Saadeh_final.pdf" OR ("25-1002" "BRIEF FOR THE UNITED STATES AS AMICUS CURIAE" "summary reversal")', max_results=8)`
   - Returned snippets from Petitioner's Supplemental Brief and docket `25-1002` amicus entries.
4. `web_search(query='"Saadeh" "D. John Sauer" OR "Solicitor General" "New Jersey State Bar" 2026', max_results=8)`
   - Returned profile metadata on SG D. John Sauer, Manhattan Institute amicus brief announcement (`March 24, 2026`), and NJ Appellate Division background items.
5. `web_search(query='"25-1002" "FREDERICK LIU" "Saadeh"', max_results=8)`
   - Returned snippets from Petitioner's Reply Brief, Supplemental Brief, and the cover/caption of `20261124144511501_Saadeh_final.pdf`.
6. `web_search(query='"Saadeh" "BRIEF FOR THE UNITED STATES AS AMICUS CURIAE" "Boy Scouts" OR "Dale" OR "standing"', max_results=8)`
   - Returned snippet from the 18-State amicus brief (`Saadeh States Amicus.pdf`) supporting Petitioner.
7. `web_search(query='"Saadeh" "CRAIG W. TRAINOR" "summary" OR "plenary" OR "standing"', max_results=8)`
   - Returned snippets from Petitioner's Supplemental Brief and DOJ Civil Rights Division background.
8. `web_search(query='"ANDREW G. BRANIFF" "DAVID N. GOLDMAN" "Saadeh"', max_results=8)`
   - Returned the full cover counsel table of `20261124144511501_Saadeh_final.pdf` (D. John Sauer, Craig W. Trainor, Hashim M. Mooppan, Frederick Liu, Andrew G. Braniff, David N. Goldman).
9. `web_search(query='("25-944" "Robinhood" "Solicitor General") OR ("25-442" "Roybal" "Solicitor General") OR ("25-828" "GEO Group" "Solicitor General")', max_results=8)`
   - Returned VitalLaw, SCOTUSblog, and Relist Watch coverage of *Robinhood Markets, Inc. v. Sodha* (No. 25-944), showing the SG recommended grant on rewritten QP1 and the Court relisted once post-CVSG (`11/6/2026` to `11/13/2026`) before granting certiorari.
10. `web_search(query='"relistwatch" "25-1002" OR ("Saadeh" "New Jersey State Bar" "summary reversal")', max_results=8)`
    - Returned Petitioner's Supplemental Brief, Law360 docket stub, and Justia page confirming the NJ Appellate Division opinion (`A-2201-22`, Dec. 20, 2024) was designated unpublished (`appellate-division-unpublished`). No forecasts surfaced.
11. `web_search(query='("25-828" "Nwauzor" "certiorari") OR ("25-442" "Roybal" "Griffith" "Solicitor General")', max_results=8)`
    - Returned SCOTUSblog pages for *Roybal v. Griffith* (No. 25-442, GVR on Nov. 9, 2026 in light of *B.P.J.* and *Skrmetti*) and *The GEO Group, Inc. v. Nwauzor* (No. 25-828, relisted once post-CVSG before denial on Nov. 16, 2026).
12. `web_search(query='"There Is No Impediment To Summary Reversal" "Saadeh"', max_results=8)`
    - Returned the Table of Contents of `20261124144511501_Saadeh_final.pdf` (`A. The decision below is egregiously wrong ... 7; B. Summary reversal is warranted ... 14; C. There is no impediment to summary reversal ... 16; Conclusion ... 21`).
13. `web_search(query='"Brill v. Guardian Life" "Saadeh" OR ("Stephen M. Shapiro" "Saadeh" "25-1002")', max_results=8)`
    - Returned snippets from Petitioner's Reply Brief, Supplemental Brief, and the Table of Authorities of `Saadeh_final.pdf`.
14. `web_search(query='"Summary reversal is warranted" "The decision below is egregiously wrong" "Saadeh"', max_results=8)`
    - Returned the Introduction snippet of `20261124144511501_Saadeh_final.pdf` ("Summary reversal is warranted. The decision below is egregiously wrong, and it makes the particularly pernicious mistake of putting a judicial imprimatur on racial discrimination. Although the Court could grant plenary review, this case does not demand full-dress briefing and argument.") and general legal commentary on the rarity of SCOTUS summary reversals.
