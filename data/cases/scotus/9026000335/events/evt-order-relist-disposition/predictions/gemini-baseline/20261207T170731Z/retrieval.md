# Retrieval Log — `scotus/9026000335` (`evt-order-relist-disposition`)

Mode: `forward` (`DECIDED_BEFORE` unset; `snapshot_date: 2026-12-07`, `cutoff: 2026-12-08`). No external forecasts or commentary predicting the Court's action on this case were sought or encountered.

## 1. Corpus Tooling (`uv run fedcourts query`)

1. **Lookup of parallel Sixth Circuit HISA petition (`No. 25-1325`, *Oklahoma v. United States*) and recent SCOTUS cert grant priors** (run in one compound shell call):
   - Command 1: `uv run fedcourts query --court scotus --docket-number 25-1325`
     - Transfer stderr line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
     - Returned: 1 row (`scotus/73500226`, *Oklahoma v. United States*, filed `2026-05-29` from `ca6` No. `22-5487`, `distributed_for_conference: "2026-12-04"`, `distribution_count: 2`, `disposition: null`, `last_live_polled: "2026-12-07"`).
   - Command 2: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
     - Transfer stderr line: ran in the same compound shell output behind Command 1 (tail collapsed in CLI output buffer after Command 1's row; served from the same ranged corpus service).
     - Returned: 10 recent `2020s` SCOTUS `granted` cert rows for structural prior inspection.

2. **Lookup of the five OT2024 Fifth Circuit predecessor HISA petitions (`24-429`, `24-433`, `24-465`, `24-472`, `24-489`)**:
   - Command loop: `for d in 24-429 24-433 24-465 24-472 24-489; do uv run fedcourts query --court scotus --docket-number "$d"; done`
   - Transfer stderr line (first iteration visible before buffer truncation): `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned: Predecessor rows confirming that the OT2024 Fifth Circuit HISA cluster (including FTC lead petition `24-429` and Texas cross-petition `24-465`) was held pending *FCC v. Consumers' Research* (2025), redistributed for the `2025-06-26` clean-up conference (`distribution_count: 3`), and disposed of by `gvr` on `2025-06-30`.

3. **Lookup of OT2023/OT2024 Sixth and Eighth Circuit predecessor HISA petitions (`23-402`, `24-420`) and recent SCOTUS `denied` / `gvr` priors**:
   - Commands (compound shell call):
     - `uv run fedcourts query --court scotus --docket-number 23-402`
     - `uv run fedcourts query --court scotus --docket-number 24-420`
     - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
     - `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
   - Transfer stderr line (first call visible before buffer truncation): `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned: Row `scotus/72479967` (`23-402`, *Oklahoma, et al. v. United States, et al.*), showing `distribution_count: 6` and `date_cert_denied: "2024-06-24"` (prior to rehearing/GVR on `2025-06-30` after the Fifth Circuit split on enforcement), plus `24-420` (*Walmsley*) and recent `denied`/`gvr` SCOTUS priors.

*(Read-only local inspection was also run on `uv run fedcourts paths --court "scotus" --docket "9026000335" --event "evt-order-relist-disposition" --role predictor`, `uv run fedcourts query --help`, and committed `metrics/statpack.json` to extract exact integer counts for the `relist`, `amicus-brief`, and `salience band` tables.)*

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `case_name="Walmsley v. FTC"`, `filed_after="2025-06-01"`):
   - Returned `count: 0` (no post-GVR published Eighth Circuit opinion under that caption).
2. `mcp_courtlistener_search` (`type="o"`, `court="ca6"`, `case_name="Oklahoma v. United States"`, `filed_after="2025-06-01"`):
   - Returned `count: 1`: *State of Oklahoma v. United States*, `163 F.4th 294`, No. `22-5487`, cluster `10760271`, filed `2025-12-17`.
3. `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `q=""Horseracing Integrity""`, `filed_after="2025-07-01"`):
   - Returned `count: 0` (confirming no post-remand Eighth Circuit opinion in *Walmsley* had issued on CourtListener, leaving the Fifth and Sixth Circuits as the two post-*Consumers' Research* appellate rulings, matching the Solicitor General's Memorandum in Opposition at p. 2).
4. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10760271`, `fields=["id", "case_name", "date_filed", "judges", "sub_opinions"]`):
   - Returned cluster metadata for *State of Oklahoma v. United States*, `163 F.4th 294` (6th Cir. Dec. 17, 2025), panel: Judges Jeffrey S. Sutton, R. Guy Cole, Jr., and Richard Allen Griffin.

## 3. Web Searches (`mcp_websearch_web_search`) & Official Docket Fetches (`web_fetch`)

1. `mcp_websearch_web_search` (`query='site:supremecourt.gov "25-1325" "Oklahoma"'`, `max_results=5`):
   - Returned official `supremecourt.gov` links to Oklahoma's Sept. 15, 2026 cert reply PDF, the Federal Respondents' Aug. 28, 2026 opposition PDF, and the `25-1325.html` docket page.
2. `mcp_websearch_web_search` (`query='"Walmsley" "Federal Trade Commission" "Eighth Circuit" 2026 "Horseracing"'`, `max_results=5`):
   - Returned references to the 2024 Eighth Circuit decision (`117 F.4th 1032`) and no 2026 Eighth Circuit merits opinion, confirming the SG's statement that only the Fifth and Sixth Circuits had issued post-*Consumers' Research* decisions.
3. `mcp_websearch_web_search` (`query='site:supremecourt.gov "26-201" "Federal Trade Commission"'`, `max_results=5`):
   - Returned official `supremecourt.gov` brief PDFs (`26-199 26-201 Gulf Coast Racing Consolidated Brief in Response.pdf` and `26-332` Cross-Petition), confirming that Nos. `26-199` and `26-201` present only the enforcement question.
4. `web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/25-1325.html` — three calls: full extraction, post-Sept. 15 extraction, and multi-table extraction past `Rescheduled`):
   - Confirmed verbatim proceedings on No. `25-1325` (*Oklahoma, et al. v. United States, et al.*): `Sep 16 2026 DISTRIBUTED for Conference of 10/9/2026`; `Sep 21 2026 Rescheduled`; `Nov 04 2026 DISTRIBUTED for Conference of 12/4/2026`; `Dec 07 2026 DISTRIBUTED for Conference of 12/11/2026`.
5. `mcp_websearch_web_search` (`query='site:supremecourt.gov "26-430" "QUESTIONS PRESENTED" OR "QUESTION PRESENTED"'`, `max_results=5`):
   - Returned the consolidated HISA Brief in Opposition (`Nos._26-332_26-335_26-430_Brief_In_Opposition.pdf`, matching provisioned `brief-in-opposition.txt`).
6. `mcp_websearch_web_search` (`query='site:supremecourt.gov "25-1325" "QUESTIONS PRESENTED" OR "QUESTION PRESENTED" "Oklahoma"'`, `max_results=5`):
   - Returned official `supremecourt.gov` snippets from `25-1325 Oklahoma CertResponse.pdf` and the Solicitor General's Sept. 30, 2026 cert reply in `26-201` (`26-201CertReply.pdf`), showing the SG's explicit disposition roadmap (grant and consolidate `26-199` and `26-201`, deny the Fifth Circuit cross-petitions, and hold `25-1325`, while refuting Oklahoma's final-judgment vehicle objection to the Fifth Circuit appeal).
7. `mcp_websearch_web_search` (`query='site:supremecourt.gov "Repole Stable" "26-199"'`, `max_results=4`):
   - Returned the cover/opening snippet of `26-199 26-201 26-332 26-335 Amicus Brief.pdf`, confirming that Repole Stable, Inc.'s vided amicus brief was filed in support of Texas, the National HBPA, and Gulf Coast Racing.
