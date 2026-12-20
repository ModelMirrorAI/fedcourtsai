# Retrieval Log (`scotus/9526000859`, `evt-motion-disposition`)

All lookups beyond the provisioned `record/` inputs (`context.json`, `snapshots/2026-12-05.json`, `documents/documents.json`, `documents/application.txt`) and repo base-rate tables (`metrics/statpack.md`, `metrics/statpack.json`) are listed below. No web searches (`google_web_search`, `web_fetch`, or `mcp_websearch_web_search`) were attempted, and no lookup queried `26A859`'s own disposition or any external forecast.

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9526000859" --event "evt-motion-disposition" --role predictor`
   - Local path resolution helper (no corpus read). Confirmed `case_id: scotus/9526000859` and event path.
2. `uv run fedcourts query --help`
   - Inspected CLI options (no corpus read).
3. `uv run fedcourts query --court scotus --docket-number 26-5900`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: 1 row (`case_id: "scotus/9026005900"`, *Anesh Gupta v. Walt Disney Company, et al.*, `date_filed: "2026-10-22"`, counsel Mary Ruth Houston for Disney respondents and SG D. John Sauer for federal respondents, `distributed_for_conference: "2027-01-08"`, `distribution_count: 1`, `cvsg_date: null`, `disposition: null`, `last_live_polled: "2026-12-15"`).
4. `uv run fedcourts query --court scotus --era 2020s --decided-before 2026-12-04 --limit 10`
   - Transfer: `ranged corpus reads: 33 GET(s), 8650752 byte(s)`
   - Result: 10 recent OT2026 resolved rows prior to `2026-12-04`, including denied non-capital private substantive applications (`26A752` *Armstrong v. Alter Trading Corp.*, `26A729` *Buenaventura v. Buot*) and denied capital stay applications (`26A753`, `26A762`, `26A686`).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026-12-04 --limit 10`
   - Transfer: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
   - Result: 10 recent OT2026 granted rows prior to `2026-12-04`, including granted substantive applications (`26A560` *Noem v. ImmDef*, `26A512` *Malliotakis v. Williams*, `26A476` *Miyares v. National TPS Alliance*), all involving governmental/institutional applicants referred to the full Court with amicus filings.

## 2. CourtListener MCP

1. `mcp_courtlistener_search(type="o", citation="792 F.2d 1069", num_results=3, fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions", "snippet"])`
   - Result (`query_id: 332bcc72`, `count: 1`): *Robert Procup v. C. Strickland*, 792 F.2d 1069 (11th Cir. July 2, 1986) (en banc) (`cluster_id: 471411`, majority `opinion_id: 9474957`).
2. `mcp_courtlistener_search(type="o", citation="912 F.2d 1144", num_results=3, fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions", "snippet"])`
   - Result (`query_id: 2747ce61`, `count: 3`): *De Long v. Hennessey*, 912 F.2d 1144 (9th Cir. Aug. 30, 1990) (`cluster_id: 8991636` / `547296`, lead `opinion_id: 8983812`).
3. `mcp_courtlistener_read_document(opinion_id=9474957, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 (of 5, `33,157` total chars) of *Procup v. Strickland*, 792 F.2d 1069 (11th Cir. 1986) (en banc), verifying the Eleventh Circuit's en banc holding vacating an overbroad total filing ban while upholding district-court authority to impose tailored pre-filing restrictions that preserve court access.
4. `mcp_courtlistener_read_document(opinion_id=8983812, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 (of 4, `24,703` total chars) of *De Long v. Hennessey*, 912 F.2d 1144 (9th Cir. 1990), verifying the Ninth Circuit's four-factor framework (notice, adequate record, substantive findings of frivolousness/harassment, and narrow tailoring) for pre-filing vexatious-litigant orders.
5. `mcp_courtlistener_search(type="o", citation="709 F.3d 1062", num_results=3, fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions"])`
   - Result (`query_id: a2005733`, `count: 1`): *Anesh Gupta v. Richard T. McGahey*, 709 F.3d 1062 (11th Cir. Feb. 15, 2013) (`cluster_id: 820662`), confirming the Applicant's prior Eleventh Circuit *Bivens*/removal litigation cited in the District Court order.

## 3. Open-Web Search

None attempted.
